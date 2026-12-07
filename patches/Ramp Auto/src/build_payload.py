#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Ramp Auto payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles rampauto.c with .text at 0x080FCE28, the firmware routine and the two RAM tables given as absolute
symbols. The two variants (., from_v20) use the same binary.
For each variant it checks:
  1. the binary equals payload/rampauto_code.bin byte for byte;
  2. the two hook instructions computed from the symbol addresses equal the bytes in that variant's patch.json;
  3. the payload fits below the airbreak-plus payload area (0x080FCF98).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x080FCE28; CODE_MAX = 0x080FCF98      # factory-erased flash between the Permode payload and the airbreak-plus area

SYMS = {'fw_stable_breathing': 0x080BA655,    # factory stable-breathing criterion (Thumb address)
        'fw_ivars': 0x2000E750,               # therapy integer variables (RAM); the float table is 0x1F8 bytes above
        'fw_ramp_timer_left': 0x20017780}     # ramp timer module, time left of the window (RAM); the ASV ramp module is 0x26C above
VARIANTS = ['.', 'from_v20']
HOOKS = [('hook_onset', 0x080BA60A, 'ra_onset_hook'), ('hook_settings_auto', 0x080EB89E, 'ra_settings_auto')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload():
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, 'rampauto.ld'); elf = os.path.join(OUT, 'rampauto.elf'); binp = os.path.join(OUT, 'rampauto_code.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % CODE + NL)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Oz', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in SYMS.items()] + ['-o', elf, os.path.join(HERE, 'rampauto.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), sym


def main():
    data, sym = compile_payload()
    assert CODE + len(data) <= CODE_MAX, 'payload too large'
    print('rampauto_code.bin  %d bytes at 0x%08X-0x%08X (%d bytes free after it), sha1 %s' % (len(data), CODE, CODE + len(data) - 1, CODE_MAX - CODE - len(data), hashlib.sha1(data).hexdigest()))
    print('  ra_onset_hook 0x%08X   ra_settings_auto 0x%08X' % (sym['ra_onset_hook'], sym['ra_settings_auto']))
    ok = True
    for sub in VARIANTS:
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        same = data == open(os.path.join(folder, 'payload', 'rampauto_code.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in HOOKS if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-9s payload %s; %d hook instructions %s' % (sub, 'IDENTICAL to the stored one' if same else 'DIFFERENT', len(HOOKS), 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
