#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Mode PCV payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles pcv.c with .text at 0x0803EA10 and the firmware routines given as absolute symbols. The two variants
differ in one symbol only, pcv_chain_mask: the routine the hooked Mask call went to in the variant's input image
(airbreak's section hook in the base image, the APAP Lowenstein hook in v25).
For each variant it checks:
  1. the binary equals payload/pcv_code.bin byte for byte;
  2. the three hook instructions and the method-table pointer computed from the symbol addresses equal the bytes in
     that variant's patch.json;
  3. the payload fits in the 2544 bytes kept for it (0x0803EA10 to 0x0803F3FF).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0803EA10; CODE_MAX = 0x0803F400      # factory-erased flash in the upper part of the configuration block

SYMS = {'fw_malloc': 0x08063D5D, 'fw_add_item': 0x08064E8D, 'fw_inplace_ctor': 0x0806645D, 'fw_item_update_visible': 0x0806E4C9,
        'fw_item_set_flag': 0x0806E4B3, 'fw_item_text': 0x08066501, 'fw_variable_get': 0x08066FC7,
        'fw_rise_update_visible': 0x08066377, 'fw_option_row': 0x08065D55, 'fw_page_row_text': 0x0806E737, 'fw_option_load': 0x0806A4E7, 'fw_option_commit': 0x0806AE3B,
        'fw_variable_set': 0x08066E7F, 'fw_string': 0x0806D09F, 'fw_wave_step': 0x080B03A5, 'fw_vent_step': 0x080A41C1,
        'fw_servo_step': 0x080ABB4D, 'fw_filter_init': 0x080BF1A1, 'fw_filter170_init': 0x080BDC43, 'fw_ivars': 0x2000E750,
        'fw_vent_obj': 0x200130C0, 'fw_servo_obj': 0x20017804}
VARIANTS = [('.', 0x080FF228), ('from_v25', 0x0803BB84)]     # folder, pcv_chain_mask
HOOKS = [('hook_mode', 0x08062058, 'pcv_hook_mode'), ('hook_rise', 0x080623DE, 'pcv_hook_rise'), ('hook_mask', 0x08062414, 'pcv_hook_mask')]
STR_MODE_BASE = 29460                          # id of the first of the 13 new string records of the Mode options
POINTERS = [('step_wave', 'pcv_wave_step')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(chain):
    os.makedirs(OUT, exist_ok=True)
    tag = 'pcv_%08X' % chain
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % CODE + NL)
    syms = dict(SYMS, pcv_chain_mask=chain | 1)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin',
           '-nostdlib', '-nostartfiles', '-fsingle-precision-constant', '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables',
           '-fno-unwind-tables', '-DSTR_MODE_BASE=%d' % STR_MODE_BASE, '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'pcv.c')]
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
        same = data == open(os.path.join(folder, 'payload', 'pcv_code.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in HOOKS if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        bad += [rid for rid, name in POINTERS if struct.pack('<I', sym[name] | 1).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-9s pcv_chain_mask 0x%08X: %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, chain, len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
        print('  payload %s; %d hook instructions and %d pointer %s' % ('IDENTICAL to the stored one' if same else 'DIFFERENT', len(HOOKS), len(POINTERS), 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
