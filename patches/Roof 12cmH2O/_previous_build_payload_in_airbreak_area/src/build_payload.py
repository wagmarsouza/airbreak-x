#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Roof 12cmH2O payload from source and check it against the patch.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm / objdump on PATH (built and checked with GCC 12.2).
It compiles roof.c to be loaded at 0x080FDB80, with the firmware functions given as absolute symbols, twice:
  base   roof_chain = 0x080FF228 (airbreak custom_menu_hook_therapy)  -> ../payload/roof.bin
  v15    roof_chain = 0x080FD9B0 (lt_hook_mask of the Learn Targets patch) -> ../v15_to_v16/payload/roof.bin
and checks, for each:
  1. the binary equals the stored payload byte for byte;
  2. the two hook instructions and the font-chain pointer computed from the symbol addresses equal the
     bytes in the corresponding patch.json.
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')

PAYLOAD = 0x080FDB80          # load address: start of an erased (0xFF) area common to the base and v15 images
PAYLOAD_MAX = 0x080FF228      # do not grow past this address (5800 bytes are erased from 0x080FDB80)

# Firmware functions used by the payload (Thumb addresses, bit 0 set).
SYMS = {'fw_add_item': 0x08064E8D, 'fw_text_or_float': 0x08065D55, 'fw_variable_get': 0x08066FC7}

VARIANTS = [('base', 0x080FF229, ROOT), ('v15', 0x080FD9B1, os.path.join(ROOT, 'v15_to_v16'))]
HOOKS = [('hook_mask_item', 0x08062414, 'roof_menu_hook'), ('hook_apnea_ceiling', 0x080B9A1A, 'roof_ceiling_hook')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_one(tag, chain):
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline='\n') as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }\n' % PAYLOAD)
    syms = dict(SYMS, roof_chain=chain)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace('\\', '/'), '-Wl,--build-id=none'] + \
          ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'roof.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), sym


def main():
    ok = True
    for tag, chain, folder in VARIANTS:
        data, sym = compile_one('roof_' + tag, chain)
        assert PAYLOAD + len(data) <= PAYLOAD_MAX, 'payload too large'
        ref = open(os.path.join(folder, 'payload', 'roof.bin'), 'rb').read()
        same = data == ref
        ok &= same
        print('%-4s roof.c -> %d bytes, sha1 %s  %s' % (tag, len(data), hashlib.sha1(data).hexdigest(), 'IDENTICAL to the stored payload' if same else 'DIFFERENT'))
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        for rid, site, name in HOOKS:
            enc = enc_bl(site, sym[name]).hex(); want = regions[rid]['new']
            ok &= enc == want
            print('     hook 0x%08X  bl %-18s 0x%08X  %s  %s' % (site, name, sym[name], enc, 'matches patch.json' if enc == want else 'patch.json has ' + str(want)))
        link = struct.pack('<I', sym['roof_sub2_node']).hex(); want = regions['font_chain_link']['new']
        ok &= link == want
        print('     font link 0x08060D2C -> roof_sub2_node 0x%08X  %s  %s' % (sym['roof_sub2_node'], link, 'matches patch.json' if link == want else 'patch.json has ' + str(want)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
