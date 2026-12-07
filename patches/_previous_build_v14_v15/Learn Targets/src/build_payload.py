#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Learn Targets payload from source and check it against the patch.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm / objdump on PATH (built and checked with GCC 12.2).
It compiles lt_pages.c (and original/lt_pages_v15.c, which has the same code with the project's original
comments) to be loaded at 0x080FD530, with the firmware functions given as absolute symbols, and checks:
  1. the binary equals ../payload/lt_pages_v15.bin byte for byte;
  2. the five hook instructions computed from the symbol addresses equal the bytes in ../patch.json.
It writes ../payload/lt_pages_v15.sym (symbol map) and ../payload/lt_pages_v15.lst (disassembly).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')

PAYLOAD = 0x080FD530          # load address: start of an erased (0xFF) area of the v14 images
PAYLOAD_MAX = 0x080FF228      # do not grow past this address (7416 bytes are erased from 0x080FD530)

# Firmware functions used by the payload (Thumb addresses, bit 0 set).
SYMS = {
    'fw_malloc': 0x08063D5D, 'fw_add_item': 0x08064E8D, 'fw_gui_create_menus': 0x08061435,
    'fw_scrollbar_init': 0x08065359, 'fw_page_action': 0x08063C29, 'fw_back_button': 0x08065605,
    'fw_text_or_float': 0x08065D55, 'fw_numeric_var': 0x0806645D, 'fw_static_string': 0x08065FD5,
    'fw_setvar_action': 0x08063BD9, 'fw_var_button': 0x0806568F, 'fw_memcpy': 0x0806852D,
    'fw_variable_set': 0x08066E7F, 'fw_variable_get': 0x08066FC7, 'fw_snprintf': 0x0806D499,
    'fw_item_draw_bg': 0x0806D55F, 'fw_style_for_state': 0x0806B287, 'fw_gui_set_color': 0x0806A215,
    'fw_item_draw_icon': 0x0806E3C9, 'fw_gui_set_text_mode': 0x0806A21D, 'fw_gui_font_default': 0x0806B243,
    'fw_gui_set_text_align': 0x0806A221, 'fw_item_height': 0x0806D47D, 'fw_gui_disp_string_at': 0x0806A23B,
    'fw_language': 0x0806D161, 'fw_static_draw': 0x08066015, 'fw_setvar_bit_clear': 0x0806710B,
    'fw_goto_default_page': 0x08063C53,
}

# Hook sites: (region id in patch.json, address of the replaced instruction, payload symbol called).
HOOKS = [
    ('hook_mask_item',    0x08062414, 'lt_hook_mask'),
    ('hook_default_page', 0x08063C58, 'lt_default_page_hook'),
    ('hook_page_create',  0x0806E28C, 'lt_create_pages'),
    ('hook_page_var',     0x0806E2F6, 'lt_page_var_hook'),
    ('hook_item_var',     0x0806E314, 'lt_item_var_hook'),
]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_one(src, tag):
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline='\n') as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }\n' % PAYLOAD)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace('\\', '/'), '-Wl,--build-id=none'] + \
          ['-Wl,--defsym=%s=0x%08X' % kv for kv in SYMS.items()] + ['-o', elf, src]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), sym, elf, nm


def main():
    ref = open(os.path.join(ROOT, 'payload', 'lt_pages_v15.bin'), 'rb').read()
    patch = json.load(open(os.path.join(ROOT, 'patch.json'), encoding='utf-8'))
    regions = {r['id']: r for r in patch['regions']}
    ok = True
    data, sym, elf, nm = compile_one(os.path.join(HERE, 'lt_pages.c'), 'lt_pages')
    same = data == ref
    ok &= same
    print('lt_pages.c              -> %4d bytes, sha1 %s  %s' % (len(data), hashlib.sha1(data).hexdigest(), 'IDENTICAL to payload/lt_pages_v15.bin' if same else 'DIFFERENT'))
    assert PAYLOAD + len(data) <= PAYLOAD_MAX, 'payload too large'
    orig = os.path.join(HERE, 'original', 'lt_pages_v15.c')
    if os.path.exists(orig):
        d2, _, _, _ = compile_one(orig, 'lt_pages_v15_original')
        ok &= d2 == ref
        print('original/lt_pages_v15.c -> %4d bytes, sha1 %s  %s' % (len(d2), hashlib.sha1(d2).hexdigest(), 'IDENTICAL' if d2 == ref else 'DIFFERENT'))
    for rid, site, name in HOOKS:
        enc = enc_bl(site, sym[name]).hex()
        want = regions[rid]['new']
        ok &= enc == want
        print('hook 0x%08X  bl %-22s 0x%08X  %s  %s' % (site, name, sym[name], enc, 'matches patch.json' if enc == want else 'patch.json has ' + str(want)))
    if same:
        with open(os.path.join(ROOT, 'payload', 'lt_pages_v15.sym'), 'w', newline='\n') as f:
            f.write(''.join(l + '\n' for l in nm.splitlines() if not l.split()[2].startswith('fw_')))
        lst = subprocess.check_output(['arm-none-eabi-objdump', '-d', '-s', '-j', '.text', elf]).decode(errors='replace')
        lst = lst.replace(elf.replace('\\', '/'), 'lt_pages.elf').replace(elf, 'lt_pages.elf')
        with open(os.path.join(ROOT, 'payload', 'lt_pages_v15.lst'), 'w', newline='\n', encoding='utf-8') as f:
            f.write(lst)
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
