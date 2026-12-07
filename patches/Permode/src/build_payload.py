#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Permode payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles permode.c with .text at 0x080FCD88 and the firmware functions given as absolute symbols, once per
variant; the variants differ only in pm_chain, the previous target of the hooked call at 0x0806E2F6:
    .           0x08066FC6  variable_get_by_id                    (base images)
    from_v19    0x08057C14  lt_page_var_hook of Learn Targets     (v19 images)
For each variant it checks:
  1. the binary equals payload/permode_code.bin byte for byte;
  2. the five hook instructions computed from the symbol addresses equal the bytes in that variant's patch.json;
  3. the payload fits below the airbreak-plus payload area (0x080FCF98).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x080FCD88; CODE_MAX = 0x080FCF98      # factory-erased flash between the Col. Palette payload and the airbreak-plus area

# Firmware functions used by the payload (Thumb addresses, bit 0 set).
SYMS = {'fw_variable_get': 0x08066FC7, 'fw_variable_set': 0x08066E7F}
VARIANTS = [('.', 0x08066FC7), ('from_v19', 0x08057C15)]
HOOKS = [('hook_style_round', 0x08062C64, 'permode_tss'), ('hook_style_bar', 0x08062ED4, 'permode_tss'),
         ('hook_style_data', 0x0806317E, 'permode_tss'), ('hook_style_ti_ie', 0x08063318, 'permode_tss'),
         ('hook_page_read', 0x0806E2F6, 'permode_page_hook')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(tag, chain):
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % CODE + NL)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in dict(SYMS, pm_chain=chain).items()] + ['-o', elf, os.path.join(HERE, 'permode.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), sym


def main():
    ok = True
    for sub, chain in VARIANTS:
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        data, sym = compile_payload('permode_' + (sub if sub != '.' else 'base'), chain)
        assert CODE + len(data) <= CODE_MAX, 'payload too large'
        same = data == open(os.path.join(folder, 'payload', 'permode_code.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in HOOKS if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-9s pm_chain 0x%08X: %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, chain & ~1, len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
        print('  permode_tss 0x%08X  permode_page 0x%08X  permode_page_hook 0x%08X' % (sym['permode_tss'], sym['permode_page'], sym['permode_page_hook']))
        print('  payload %s; %d hook instructions %s' % ('IDENTICAL to the stored one' if same else 'DIFFERENT', len(HOOKS), 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
