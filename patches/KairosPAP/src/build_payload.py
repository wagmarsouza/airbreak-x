#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the KPAP payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles kpap.c with .text at 0x0803F400, the SD card record routine (kp_epr_step) at 0x0803BD00 and the rule between KPAP and
the factory EPR (code and three method tables) at 0x08022C00, hard float, the firmware routines and the therapy variable table
given as absolute symbols. The two variants differ in two symbols: kp_chain, the routine that the hooked call of the Settings
list builder went to in the variant's input image (airbreak's therapy-section hook in the base image, the Roof 12cmH2O hook in
v22), and kp_registry, the address of the record this patch adds to the airbreak-plus menu registry (the first free one).
For each variant it checks:
  1. the binaries equal payload/kpap_code.bin and payload/kpap_card_record.bin byte for byte, and
     payload/kpap_comfort_rule.bin in every word the source defines. The three method tables in that block are copies
     of factory tables: the source defines only the entries it replaces and leaves the others 0; in the stored payload
     those words hold the factory entries, read from the input image when the patch was made. They are listed;
  2. the two hook instructions and the two method-table pointers computed from the symbol addresses equal the bytes
     in that variant's patch.json;
  3. the payload fits in the 1792 bytes kept for it (0x0803F400-0x0803FAFF), the card record routine in its 256 and
     the rule block in its 1024 (0x08022C00-0x08022FFF).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0803F400; CODE_MAX = 0x0803FB00      # factory-erased flash in the upper part of the configuration block
TAIL = 0x0803BD00; TAIL_MAX = 0x0803BE00      # second area, factory-erased too: kp_epr_step (the SD card record)
MENU = 0x08022C00; MENU_MAX = 0x08023000      # third area, factory-erased too: KPAP x EPR, the last setting wins

SYMS = {'fw_pressure_final': 0x080BC993,      # pressure_limit_max_difference (Thumb address)
        'fw_epr_step': 0x080BC081,            # pass routine of the factory EPR module
        'fw_variable_get': 0x08066FC7,        # variable_get_by_id
        'fw_add_item': 0x08064E8D,            # scrollbar_add_item
        'fw_text_or_float': 0x08065D55,       # creates an item bound to a g[8] option variable
        'fw_variable_set': 0x08066E7F,        # variable_set_by_id
        'fw_item_update_visible': 0x0806E4C9, # entry 12 of the row classes
        'fw_set_commit': 0x08065881,          # entry 3 of the option set of a row with a page
        'kp_chain_epr_row': 0x08065D55,       # what the call that creates the EPR row went to: fw_text_or_float
        'fw_ivars': 0x2000E750}               # therapy integer variables (RAM); the float table is 0x1F8 bytes above
VARIANTS = [('.', 0x080FF228, 0x080637C6), ('from_v22', 0x0805FB54, 0x080637CE)]     # folder, kp_chain, kp_registry
HOOK = ('hook_mask_item', 0x08062414, 'kp_menu_hook')
HOOK2 = ('hook_epr_row', 0x0806256E, 'kp_hook_epr')
TABLES = (('kp_epr_inplace', 33), ('kp_epr_page', 33), ('kp_epr_set', 16))     # copies of factory method tables: symbol, words
POINTER = ('pressure_final_pointer', 'kp_pressure_final')
POINTER2 = ('epr_step_pointer', 'kp_epr_step')


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(chain, registry):
    os.makedirs(OUT, exist_ok=True)
    tag = 'kpap_%08X' % chain
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } . = 0x%08X; .kptail : { *(.kptail*) } . = 0x%08X; .kpmenu : { *(.kpmenu) *(.kpmenud) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (CODE, TAIL, MENU) + NL)
    syms = dict(SYMS, kp_chain=chain | 1, kp_registry=registry)
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
           '-Wall', '-Wextra', '-Werror', '-Wdouble-promotion', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables',
           '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'kpap.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', elf, binp])
    tailp = os.path.join(OUT, tag + '_tail.bin'); subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.kptail', elf, tailp])
    menup = os.path.join(OUT, tag + '_menu.bin'); subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.kpmenu', elf, menup])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), open(tailp, 'rb').read(), open(menup, 'rb').read(), sym


def same_but_tables(menu, stored, sym):
    """the compiled rule block against the stored one: equal everywhere but in the table words the source leaves 0"""
    if len(menu) != len(stored): return False, []
    filled = set()
    for name, words in TABLES:
        off = sym[name] - MENU
        for k in range(words):
            if menu[off + 4 * k:off + 4 * k + 4] == bytes(4): filled.add(off + 4 * k)
    ok = all(menu[i] == stored[i] for i in range(len(menu)) if (i & ~3) not in filled)
    return ok, sorted(filled)


def main():
    ok = True
    for sub, chain, registry in VARIANTS:
        data, tail, menu, sym = compile_payload(chain, registry)
        assert CODE + len(data) <= CODE_MAX and TAIL + len(tail) <= TAIL_MAX and sym['kp_epr_step'] == TAIL and MENU + len(menu) <= MENU_MAX, 'payload too large or out of place'
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        rule_ok, filled = same_but_tables(menu, open(os.path.join(folder, 'payload', 'kpap_comfort_rule.bin'), 'rb').read(), sym)
        same = data == open(os.path.join(folder, 'payload', 'kpap_code.bin'), 'rb').read() and tail == open(os.path.join(folder, 'payload', 'kpap_card_record.bin'), 'rb').read() and rule_ok
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = []
        if enc_bl(HOOK[1], sym[HOOK[2]]).hex() != regions[HOOK[0]]['new']: bad.append(HOOK[0])
        if enc_bl(HOOK2[1], sym[HOOK2[2]]).hex() != regions[HOOK2[0]]['new']: bad.append(HOOK2[0])
        if struct.pack('<I', sym[POINTER[1]] | 1).hex() != regions[POINTER[0]]['new']: bad.append(POINTER[0])
        if struct.pack('<I', sym[POINTER2[1]] | 1).hex() != regions[POINTER2[0]]['new']: bad.append(POINTER2[0])
        ok &= same and not bad
        print('variant %-9s kp_chain 0x%08X: %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, chain, len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
        print('  kp_pressure_final 0x%08X   kp_menu_hook 0x%08X   kp_epr_step 0x%08X (%d bytes)   kp_hook_epr 0x%08X (rule block %d bytes at 0x%08X)' % (
            sym['kp_pressure_final'], sym['kp_menu_hook'], sym['kp_epr_step'], len(tail), sym['kp_hook_epr'], len(menu), MENU))
        print('  payload %s (%d table words of the rule block hold factory entries, not compared); hook instructions and method pointers %s' % (
            'IDENTICAL to the stored one' if same else 'DIFFERENT', len(filled), 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
