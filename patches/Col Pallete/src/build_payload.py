#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Col. Palette payload from source and check it against the three patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles palette.c with .text at 0x080FCD18 and the firmware functions given as absolute symbols.  The three
variants (., from_v16_roof, from_v17_roof) use the same binary: in all six input images the two hooked calls
go to scrollbar_add_item (0x08064E8C), which is the value of pal_chain.
For each variant it checks:
  1. the binary equals payload/palette_code.bin byte for byte;
  2. the two hook instructions computed from the symbol address equal the bytes in that variant's patch.json;
  3. the method pointer stored by pal_menu_hook is pal_leave_edit (Thumb address) and the payload fits below
     the airbreak-plus payload area (0x080FCF98).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x080FCD18; CODE_MAX = 0x080FCF98      # 640 factory-erased bytes between the end of the factory image and the airbreak-plus area

# Firmware functions used by the payload (Thumb addresses, bit 0 set).
SYMS = {'fw_malloc': 0x08063D5D, 'fw_memcpy': 0x0806852D, 'fw_add_item': 0x08064E8D, 'fw_text_or_float': 0x08065D55,
        'fw_variable_get': 0x08066FC7, 'fw_set_palette': 0x0806B29F, 'fw_option_leave_edit': 0x08065BF1,
        'pal_chain': 0x08064E8D}
VARIANTS = ['.', 'from_v16_roof', 'from_v17_roof']
HOOKS = [('hook_airplane_a', 0x08061708, 'pal_menu_hook'), ('hook_airplane_b', 0x08061914, 'pal_menu_hook')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload():
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, 'palette.ld'); elf = os.path.join(OUT, 'palette.elf'); binp = os.path.join(OUT, 'palette_code.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % CODE + NL)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in SYMS.items()] + ['-o', elf, os.path.join(HERE, 'palette.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), sym


def main():
    data, sym = compile_payload()
    assert CODE + len(data) <= CODE_MAX, 'payload too large'
    print('palette_code.bin  %d bytes at 0x%08X-0x%08X, sha1 %s' % (len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
    print('  pal_leave_edit 0x%08X   pal_menu_hook 0x%08X' % (sym['pal_leave_edit'], sym['pal_menu_hook']))
    ptr_ok = struct.pack('<I', sym['pal_leave_edit'] | 1) in data and struct.pack('<I', 0x080F3714) in data
    print('  literal pool holds the method table address and pal_leave_edit: %s' % ('yes' if ptr_ok else 'NO'))
    ok = ptr_ok
    for sub in VARIANTS:
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        same = data == open(os.path.join(folder, 'payload', 'palette_code.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in HOOKS if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-14s payload %s; %d hook instructions %s' % (sub, 'IDENTICAL to the stored one' if same else 'DIFFERENT',
                                                                      len(HOOKS), 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
