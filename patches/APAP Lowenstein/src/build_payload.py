#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the APAP Lowenstein payload from source and check it against the three patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
It compiles apaplow.c with .text at 0x0803E000, a second area at 0x0803BA00 and a third at 0x08023000, the firmware
routines given as absolute symbols. The variants differ in: lw_chain_mask, the routine the hooked Mask call went to
in the variant's input image (airbreak's section hook in the base image, the Roof 12cmH2O hook in v22h, the KPAP
hook in v23h); fw_epr_step, what the pass routine of the EPR module was in that image; and, only for the input
that has the KairosPAP package (v23h), HAS_KPAP=1 with lw_kpap_registry, the address of the record of the KPAP row
in the menu registry (the rule between softPAP and KPAP is compiled in only then).
For each variant it checks:
  1. the three binaries equal payload/apaplow_code.bin, payload/apaplow_second_area.bin and
     payload/apaplow_third_area.bin byte for byte;
  2. the four hook instructions and the four method-table pointers computed from the symbol addresses equal the
     bytes in that variant's patch.json;
  3. each block fits in the flash kept for it.
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0803E000; CODE_MAX = 0x0803EA10      # factory-erased flash in the upper part of the configuration block (the PCV package starts at 0x0803EA10)
TAIL = 0x0803BA00; TAIL_MAX = 0x0803BD00      # second area, factory-erased too: lw_snore_step, lw_apnea_step, lw_epr_record
PRE = 0x08023000; PRE_MAX = 0x08023800        # third area, factory-erased too: lw_softpap

SYMS = {'fw_malloc': 0x08063D5D, 'fw_add_item': 0x08064E8D, 'fw_inplace_ctor': 0x0806645D, 'fw_item_update_visible': 0x0806E4C9,
        'fw_item_set_flag': 0x0806E4B3, 'fw_variable_get': 0x08066FC7, 'fw_variable_set': 0x08066E7F, 'fw_flat_step': 0x080B7231,
        'fw_snore_step': 0x080B2F89, 'fw_apnea_step': 0x080B96F5, 'fw_fvar_ptr': 0x080A082B, 'fw_ivars': 0x2000E750}
# folder, lw_chain_mask, fw_epr_step = what the pass routine of the EPR module was in the input image (the factory routine, or
# kp_epr_step of the KairosPAP package in the image that has it)
# the last item: the record of the KPAP row in the menu registry of the input image, or None when the input has no KairosPAP package
VARIANTS = [('.', 0x080FF228, 0x080BC081, None), ('from_v22h', 0x0805FB54, 0x080BC081, None), ('from_v23h', 0x0803F9B6, 0x0803BD01, 0x080637CE)]
HOOKS = [('hook_mask', 0x08062414, 'lw_hook_mask'), ('hook_epr', 0x08062576, 'lw_hook_epr'), ('hook_eprlevel', 0x080625A6, 'lw_hook_eprlevel'),
         ('hook_card_pressure', 0x080D0726, 'lw_card_pressure')]
POINTERS = [('step_flat', 'lw_flat_step'), ('step_snore', 'lw_snore_step'), ('step_apnea', 'lw_apnea_step'), ('step_epr', 'lw_epr_record')]


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(chain, prev_epr, kpap_registry):
    os.makedirs(OUT, exist_ok=True)
    tag = 'apaplow_%08X' % chain
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .lwpre : { *(.lwpre) } . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } . = 0x%08X; .lwtail : { *(.lwtail) *(.lwtail2) *(.lwtail3) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (PRE, CODE, TAIL) + NL)
    syms = dict(SYMS, lw_chain_mask=chain | 1, fw_epr_step=prev_epr)
    if kpap_registry is not None: syms['lw_kpap_registry'] = kpap_registry
    cmd = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin',
           '-nostdlib', '-nostartfiles', '-fsingle-precision-constant', '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables',
           '-fno-unwind-tables', '-DHAS_KPAP=%d' % (kpap_registry is not None), '-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none']
    cmd += ['-Wl,--defsym=%s=0x%08X' % kv for kv in syms.items()] + ['-o', elf, os.path.join(HERE, 'apaplow.c')]
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', elf, binp])
    tailp = os.path.join(OUT, tag + '_tail.bin'); subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.lwtail', elf, tailp])
    prep = os.path.join(OUT, tag + '_pre.bin'); subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.lwpre', elf, prep])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), open(tailp, 'rb').read(), open(prep, 'rb').read(), sym


def main():
    ok = True
    for sub, chain, prev_epr, kpap_registry in VARIANTS:
        data, tail, pre, sym = compile_payload(chain, prev_epr, kpap_registry)
        assert CODE + len(data) <= CODE_MAX and TAIL + len(tail) <= TAIL_MAX and PRE + len(pre) <= PRE_MAX, 'payload too large'
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        same = data == open(os.path.join(folder, 'payload', 'apaplow_code.bin'), 'rb').read() and tail == open(os.path.join(folder, 'payload', 'apaplow_second_area.bin'), 'rb').read() \
            and pre == open(os.path.join(folder, 'payload', 'apaplow_third_area.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in HOOKS if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        bad += [rid for rid, name in POINTERS if struct.pack('<I', sym[name] | 1).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-10s lw_chain_mask 0x%08X: %d bytes at 0x%08X-0x%08X, sha1 %s' % (sub, chain, len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest()))
        print('  second area %d bytes at 0x%08X-0x%08X; the EPR pass routine it chains to: 0x%08X' % (len(tail), TAIL, TAIL + len(tail) - 1, prev_epr))
        print('  third area %d bytes at 0x%08X-0x%08X; rule between softPAP and KPAP compiled in: %s' % (len(pre), PRE, PRE + len(pre) - 1, 'yes' if kpap_registry is not None else 'no'))
        print('  payload %s; 4 hook instructions and 4 pointers %s' % ('IDENTICAL to the stored one' if same else 'DIFFERENT', 'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
