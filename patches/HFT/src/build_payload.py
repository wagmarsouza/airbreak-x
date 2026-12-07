#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the injected code of the Mode HFT package from src/hft.c and compare it with the stored payloads and with patch.json.

    python src/build_payload.py            (run from anywhere; needs arm-none-eabi-gcc on the PATH)

For each variant (src/variants.json) the source is compiled and linked at the address of the package. Three method tables of the source
have only their own entries filled in; the other words are copies of the table the INPUT image uses (factory tables on the base image; the
tables of the Mode APAP F&P package on v27). Those words are stored in variants.json and written into the payload here, as the build did.
Then: the payload must be byte for byte the stored one, and the three hook instructions and the method-table pointer of patch.json must be
the ones that lead to this code."""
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
    d = os.path.join(PKG, sub); tmp = tempfile.mkdtemp(prefix='hft_bp_')
    ld = os.path.join(tmp, 'hft.ld'); elf = os.path.join(tmp, 'hft.elf'); binp = os.path.join(tmp, 'hft.bin')
    code_at = v['code']
    with open(ld, 'w', newline='\n') as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }\n' % code_at)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib',
           '-nostartfiles', '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables'] + v['flags']
    cmd += ['-D%s=%s' % kv for kv in v['defs'].items()] + ['-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in v['syms'].items()] + ['-o', elf, os.path.join(HERE, 'hft.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    sym = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode().splitlines() if len(l.split()) == 3}
    code = bytearray(open(binp, 'rb').read())
    for name, t in v['tables'].items():
        at = sym[name] - code_at
        for k, word in enumerate(t['words']):
            mine = struct.unpack_from('<I', code, at + 4 * k)[0]
            if k in t['own']:
                if not (code_at <= mine < code_at + len(code)): raise SystemExit('%s: own entry %d does not point into the code' % (name, k - 2))
            else:
                if mine != 0: raise SystemExit('%s: word %d is not empty in the source' % (name, k))
                struct.pack_into('<I', code, at + 4 * k, word)
    code = bytes(code)
    stored = open(os.path.join(d, 'payload', 'hft_code.bin'), 'rb').read()
    pj = json.load(open(os.path.join(d, 'patch.json'), encoding='utf-8'))
    pc = region(pj, 'payload_code')
    ok = code == stored and int(pc['address'], 16) == code_at and pc['length'] == len(code)
    print('variant %-9s %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, len(code), code_at, code_at + len(code) - 1, hashlib.sha1(code).hexdigest()))
    n = 0
    for rid, site, name in v['hooks']:
        r = region(pj, rid)
        good = int(r['address'], 16) == site and r['new'] == enc_bl(site, sym[name]).hex()
        ok = ok and good; n += good
    for rid, name in v['pointers']:
        r = region(pj, rid)
        good = r['new'] == struct.pack('<I', sym[name] | 1).hex()
        ok = ok and good; n += good
    print('  payload %s the stored one; %d of %d hook instructions and pointers match patch.json' % ('IDENTICAL to' if code == stored else 'DIFFERENT from', n, len(v['hooks']) + len(v['pointers'])))
    return ok


if __name__ == '__main__':
    V = json.load(open(os.path.join(HERE, 'variants.json'), encoding='utf-8'))
    res = [build(sub, v) for sub, v in V.items()]
    print('RESULT: %s' % ('OK' if all(res) else 'FAILED'))
    sys.exit(0 if all(res) else 1)
