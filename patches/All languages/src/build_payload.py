#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the injected code of the All languages package from src/all_languages.c and compare it with the stored payloads and with patch.json.

    python src/build_payload.py            (run from anywhere; needs arm-none-eabi-gcc on the PATH)

For each variant (src/variants.json) the source is compiled and linked at the address of the package. The payload must be byte for byte the
stored one, and the hook instruction of patch.json must be the one that leads to this code."""
import hashlib, json, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)


def enc_bl(site, target):
    off = (target & ~1) - (site + 4)
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1; imm10 = (off >> 12) & 0x3FF; imm11 = (off >> 1) & 0x7FF
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | imm10, 0xD000 | (j1 << 13) | (j2 << 11) | imm11)


def region(pj, rid):
    for r in pj['regions']:
        if r['id'] == rid: return r
    raise SystemExit('patch.json has no region ' + rid)


def build(sub, v):
    d = os.path.join(PKG, sub); tmp = tempfile.mkdtemp(prefix='al_bp_')
    ld = os.path.join(tmp, 'al.ld'); elf = os.path.join(tmp, 'al.elf'); binp = os.path.join(tmp, 'al.bin')
    code_at = v['code']
    with open(ld, 'w', newline='\n') as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }\n' % code_at)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles', '-Wall', '-Wextra', '-Werror',
           '-fno-asynchronous-unwind-tables', '-fno-unwind-tables']
    cmd += ['-D%s=%s' % kv for kv in v['defs'].items()] + ['-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in v['syms'].items()] + ['-o', elf, os.path.join(HERE, 'all_languages.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    sym = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode().splitlines() if len(l.split()) == 3}
    code = open(binp, 'rb').read()
    stored = open(os.path.join(d, 'payload', 'al_code.bin'), 'rb').read()
    pj = json.load(open(os.path.join(d, 'patch.json'), encoding='utf-8'))
    pc = region(pj, 'payload_code')
    ok = code == stored and int(pc['address'], 16) == code_at and pc['length'] == len(code)
    print('variant %-10s %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, len(code), code_at, code_at + len(code) - 1, hashlib.sha1(code).hexdigest()))
    n = 0
    for rid, site, name in v['hooks']:
        r = region(pj, rid)
        good = int(r['address'], 16) == site and r['new'] == enc_bl(site, sym[name]).hex()
        ok = ok and good; n += good
    print('  payload %s the stored one; %d of %d hook instructions match patch.json' % ('IDENTICAL to' if code == stored else 'DIFFERENT from', n, len(v['hooks'])))
    return ok


if __name__ == '__main__':
    V = json.load(open(os.path.join(HERE, 'variants.json'), encoding='utf-8'))
    res = [build(sub, v) for sub, v in V.items()]
    print('RESULT: %s' % ('OK' if all(res) else 'FAILED'))
    sys.exit(0 if all(res) else 1)
