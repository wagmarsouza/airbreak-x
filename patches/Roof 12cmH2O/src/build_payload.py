#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Roof 12cmH2O payload from source and check it against the three patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles roof.c with
    .text    at 0x0805FB54   roof_menu_hook, roof_ceiling_hook, roof_title_id_hook
    .roof_b  at 0x0809990E   roof_pick, roof_label_id_hook
    .rodata  at 0x0803FEEC   the U+2082 glyph
and the firmware functions given as absolute symbols, once per variant; the variants differ only in roof_chain,
the previous target of the hooked call at 0x08062414:
    .                     0x080FF228  airbreak custom_menu_hook_therapy   (base images)
    from_v15              0x080FD9B0  lt_hook_mask of the first Learn Targets layout
    from_v16_relocated    0x08057EF8  lt_hook_mask of the relocated layout
For each variant it checks:
  1. the three binaries equal payload/roof_code.bin, payload/roof_label.bin and payload/roof_glyph.bin byte for byte;
  2. the eleven hook instructions and the font-chain pointer computed from the symbol addresses equal the bytes in
     that variant's patch.json.
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0805FB54; CODE_MAX = 0x0805FBAC      # 88 erased bytes before the character table of the menu font
CODE2 = 0x0809990E; CODE2_MAX = 0x0809993C    # 46 erased bytes at the end of a font-storage range freed by the base
DATA = 0x0803FEEC; DATA_MAX = 0x0803FF16      # erased configuration-block flash just below the cmH2O label text

# Firmware functions used by the payload (Thumb addresses, bit 0 set).
SYMS = {'fw_add_item': 0x08064E8D, 'fw_text_or_float': 0x08065D55, 'fw_variable_get': 0x08066FC7, 'fw_name_string_id': 0x08066C6F}
VARIANTS = [('.', 0x080FF229), ('from_v15', 0x080FD9B1), ('from_v16_relocated', 0x08057EF9)]
HOOKS = [('hook_mask_item', 0x08062414, 'roof_menu_hook'), ('hook_apnea_ceiling', 0x080B9A1A, 'roof_ceiling_hook')]
NAME_SITES = [0x0806462A, 0x08067A6C, 0x08067F4A, 0x08067FA6, 0x0806810A, 0x08068142, 0x0806849C, 0x0806E666]
HOOKS += [('name_site_%d' % (i + 1), a, 'roof_label_id_hook') for i, a in enumerate(NAME_SITES)]
HOOKS += [('hook_title_id', 0x0806E8BA, 'roof_title_id_hook')]
SECTIONS = (('.text', 'roof_code.bin'), ('.roof_b', 'roof_label.bin'), ('.rodata', 'roof_glyph.bin'))


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(tag, chain):
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { .text 0x%08X : { *(.text*) } .roof_b 0x%08X : { *(.roof_b*) } .rodata 0x%08X : { *(.rodata*) *(.data*) } '
                '/DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (CODE, CODE2, DATA) + NL)
    syms = dict(SYMS, roof_chain=chain)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'roof.c')]
    subprocess.check_call(cmd)
    parts = {}
    for sec, name in SECTIONS:
        binp = os.path.join(OUT, tag + '_' + name)
        subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', sec, elf, binp])
        parts[name] = open(binp, 'rb').read()
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return parts, sym


def main():
    ok = True
    for sub, chain in VARIANTS:
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        parts, sym = compile_payload('roof_' + (sub if sub != '.' else 'base'), chain)
        assert CODE + len(parts['roof_code.bin']) <= CODE_MAX and CODE2 + len(parts['roof_label.bin']) <= CODE2_MAX
        assert DATA + len(parts['roof_glyph.bin']) <= DATA_MAX, 'payload too large'
        print('variant %s (roof_chain 0x%08X)' % (sub, chain & ~1))
        for name, data in parts.items():
            ref = open(os.path.join(folder, 'payload', name), 'rb').read()
            same = data == ref
            ok &= same
            print('  %-15s %3d bytes, sha1 %s  %s' % (name, len(data), hashlib.sha1(data).hexdigest(), 'IDENTICAL to the stored payload' if same else 'DIFFERENT'))
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = 0
        for rid, site, name in HOOKS:
            enc = enc_bl(site, sym[name]).hex(); want = regions[rid]['new']
            if enc != want:
                bad += 1; print('  hook 0x%08X  bl %s: computed %s, patch.json has %s' % (site, name, enc, want))
        link = struct.pack('<I', sym['roof_sub2_node']).hex()
        if link != regions['font_chain_link']['new']:
            bad += 1; print('  font link: computed %s, patch.json has %s' % (link, regions['font_chain_link']['new']))
        ok &= bad == 0
        print('  %d hook instructions and the font pointer: %s' % (len(HOOKS), 'match patch.json' if bad == 0 else '%d MISMATCH' % bad))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
