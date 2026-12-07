#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Auto Light payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles autolight.c with .text at 0x0803FC00 and the firmware routines given as absolute symbols. The two
variants differ in one symbol only, al_chain: the routine that the two hooked calls of the My Options builder went to
in the variant's input image (the list append in the base image, the Col. Palette hook in v21).
For each variant it checks:
  1. the binary equals payload/autolight_code.bin byte for byte;
  2. the three hook instructions computed from the symbol addresses equal the bytes in that variant's patch.json;
  3. the payload fits in the 96 bytes kept for it.
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0803FC00; CODE_MAX = 0x0803FC60      # factory-erased flash at the top of the configuration block

SYMS = {'fw_add_item': 0x08064E8D,            # scrollbar_add_item (Thumb address)
        'fw_text_or_float': 0x08065D55,       # creates an item bound to a g[8] option variable
        'fw_variable_get': 0x08066FC7}        # variable_get_by_id
VARIANTS = [('.', 0x08064E8C), ('from_v21', 0x080FCD32)]     # folder, al_chain
HOOKS = [('hook_airplane_a', 0x08061708, 'al_menu_hook'), ('hook_airplane_b', 0x08061914, 'al_menu_hook'),
         ('hook_timeout_gate', 0x0807A120, 'al_timeout_gate')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(chain):
    os.makedirs(OUT, exist_ok=True)
    tag = 'autolight_%08X' % chain
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % CODE + NL)
    syms = dict(SYMS, al_chain=chain | 1)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'autolight.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), sym


def main():
    ok = True
    for sub, chain in VARIANTS:
        data, sym = compile_payload(chain)
        assert CODE + len(data) <= CODE_MAX, 'payload too large'
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        same = data == open(os.path.join(folder, 'payload', 'autolight_code.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in HOOKS if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-9s al_chain 0x%08X: %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, chain, len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
        print('  al_menu_hook 0x%08X   al_timeout_gate 0x%08X   payload %s; %d hook instructions %s' % (
            sym['al_menu_hook'], sym['al_timeout_gate'], 'IDENTICAL to the stored one' if same else 'DIFFERENT', len(HOOKS), 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
