#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the KPAP payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles kpap.c with .text at 0x0803F400 and the SD card record routine (kp_epr_step) at 0x0803BD00, hard float, the firmware routines and the therapy variable table given as
absolute symbols. The two variants differ in one symbol only, kp_chain: the routine that the hooked call of the
Settings list builder went to in the variant's input image (airbreak's therapy-section hook in the base image, the
Roof 12cmH2O hook in v22).
For each variant it checks:
  1. the two binaries equal payload/kpap_code.bin and payload/kpap_card_record.bin byte for byte;
  2. the hook instruction and the two method-table pointers computed from the symbol addresses equal the bytes in
     that variant's patch.json;
  3. the payload fits in the 1792 bytes kept for it (0x0803F400-0x0803FAFF) and the card record routine in its 256.
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0803F400; CODE_MAX = 0x0803FB00      # factory-erased flash in the upper part of the configuration block
TAIL = 0x0803BD00; TAIL_MAX = 0x0803BE00      # second area, factory-erased too: kp_epr_step (the SD card record)

SYMS = {'fw_pressure_final': 0x080BC993,      # pressure_limit_max_difference (Thumb address)
        'fw_epr_step': 0x080BC081,            # pass routine of the factory EPR module
        'fw_variable_get': 0x08066FC7,        # variable_get_by_id
        'fw_add_item': 0x08064E8D,            # scrollbar_add_item
        'fw_text_or_float': 0x08065D55,       # creates an item bound to a g[8] option variable
        'fw_ivars': 0x2000E750}               # therapy integer variables (RAM); the float table is 0x1F8 bytes above
VARIANTS = [('.', 0x080FF228), ('from_v22', 0x0805FB54)]     # folder, kp_chain
HOOK = ('hook_mask_item', 0x08062414, 'kp_menu_hook')
POINTER = ('pressure_final_pointer', 'kp_pressure_final')
POINTER2 = ('epr_step_pointer', 'kp_epr_step')


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(chain):
    os.makedirs(OUT, exist_ok=True)
    tag = 'kpap_%08X' % chain
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } . = 0x%08X; .kptail : { *(.kptail*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (CODE, TAIL) + NL)
    syms = dict(SYMS, kp_chain=chain | 1)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-Wdouble-promotion', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'kpap.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', elf, binp])
    tailp = os.path.join(OUT, tag + '_tail.bin'); subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.kptail', elf, tailp])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), open(tailp, 'rb').read(), sym


def main():
    ok = True
    for sub, chain in VARIANTS:
        data, tail, sym = compile_payload(chain)
        assert CODE + len(data) <= CODE_MAX and TAIL + len(tail) <= TAIL_MAX and sym['kp_epr_step'] == TAIL, 'payload too large or out of place'
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        same = data == open(os.path.join(folder, 'payload', 'kpap_code.bin'), 'rb').read() and tail == open(os.path.join(folder, 'payload', 'kpap_card_record.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = []
        if enc_bl(HOOK[1], sym[HOOK[2]]).hex() != regions[HOOK[0]]['new']: bad.append(HOOK[0])
        if struct.pack('<I', sym[POINTER[1]] | 1).hex() != regions[POINTER[0]]['new']: bad.append(POINTER[0])
        if struct.pack('<I', sym[POINTER2[1]] | 1).hex() != regions[POINTER2[0]]['new']: bad.append(POINTER2[0])
        ok &= same and not bad
        print('variant %-9s kp_chain 0x%08X: %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, chain, len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
        print('  kp_pressure_final 0x%08X   kp_menu_hook 0x%08X   kp_epr_step 0x%08X (%d bytes)   payload %s; hook instruction and method pointers %s' % (
            sym['kp_pressure_final'], sym['kp_menu_hook'], sym['kp_epr_step'], len(tail), 'IDENTICAL to the stored one' if same else 'DIFFERENT', 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
