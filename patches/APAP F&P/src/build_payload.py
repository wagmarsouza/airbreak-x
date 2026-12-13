#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the Mode APAP F&P payload from source and check it against the two patch variants.

    python build_payload.py

Needs arm-none-eabi-gcc / objcopy / nm on PATH (built and checked with GCC 12.2).
The payload has one or two compilation units, linked at 0x0803BF80 (and, for the routines of the menu rows, in a second area at
0x08023800) with the firmware routines given as absolute symbols:
  apapfp.c       Mode page, SensAwake row, pressure response      (-fsingle-precision-constant -ffp-contract=off -fno-strict-aliasing)
  kpap_modes.c   KPAP in Mode APAP and Mode AutoSet for Her; only in the variant built on an image that has the KairosPAP
                 package; it includes kpap_step.inc, the unchanged text of that package's comfort layer, and is compiled
                 with that package's options
What differs between the variants is in variants.json: the routines each entry point chains to in the variant's input
image, the number of the new Mode option and the order of the Mode page.
For each variant it checks:
  1. the two binaries equal payload/apapfp_code.bin and payload/apapfp_second_area.bin byte for byte;
  2. the hook instructions and the method-table pointers computed from the symbol addresses equal the bytes in that
     variant's patch.json;
  3. the payload fits in the flash kept for it (0x0803BF80 to 0x0803D5FF, and 0x08023800 to 0x08023FFF).
Nothing outside this patch folder is read or written, and no firmware image is touched.
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'build')
NL = chr(10)

CODE = 0x0803BF80; CODE_MAX = 0x0803D600      # factory-erased flash of the configuration block, below the areas of the other packages
AREA2 = 0x08023800; AREA2_END = 0x08024000    # second area, factory-erased too: the routines of the menu rows
COMMON = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib',
          '-nostartfiles', '-Wall', '-Wextra', '-Werror', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables']


def enc_bl(pc, target):
    """Thumb-2 BL from address pc to target."""
    off = (target & ~1) - (pc + 4)
    assert -(1 << 24) <= off < (1 << 24), 'BL out of range'
    s = (off >> 24) & 1; i1 = (off >> 23) & 1; i2 = (off >> 22) & 1
    j1 = (~(i1 ^ s)) & 1; j2 = (~(i2 ^ s)) & 1
    return struct.pack('<HH', 0xF000 | (s << 10) | ((off >> 12) & 0x3FF), 0xD000 | (j1 << 13) | (j2 << 11) | ((off >> 1) & 0x7FF))


def compile_payload(tag, v):
    os.makedirs(OUT, exist_ok=True)
    ld = os.path.join(OUT, tag + '.ld'); elf = os.path.join(OUT, tag + '.elf'); binp = os.path.join(OUT, tag + '.bin')
    with open(ld, 'w', newline=NL) as f:
        f.write('SECTIONS { . = 0x%08X; .fp2 : { *(.fp2*) } . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (AREA2, CODE) + NL)
    objs = []
    for src, flags in v['units']:
        obj = os.path.join(OUT, tag + '_' + os.path.splitext(src)[0] + '.o')
        subprocess.check_call(COMMON + flags + ['-I', HERE] + ['-D%s=%s' % kv for kv in v['defs'].items()] + ['-c', '-o', obj, os.path.join(HERE, src)])
        objs.append(obj)
    cmd = COMMON + ['-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none'] + ['-Wl,--defsym=%s=0x%08X' % (k, x) for k, x in v['syms'].items()] + ['-o', elf] + objs
    subprocess.check_call(cmd)
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', elf, binp])
    binp2 = os.path.join(OUT, tag + '_2.bin'); subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.fp2', elf, binp2])
    nm = subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode()
    sym = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    return open(binp, 'rb').read(), open(binp2, 'rb').read(), sym


def main():
    variants = json.load(open(os.path.join(HERE, 'variants.json'), encoding='utf-8'))
    ok = True
    for sub, v in variants.items():
        data, data2, sym = compile_payload('apapfp_' + (sub if sub != '.' else 'base'), v)
        assert CODE + len(data) <= CODE_MAX and AREA2 + len(data2) <= AREA2_END, 'payload too large'
        folder = os.path.join(ROOT, sub) if sub != '.' else ROOT
        same = data == open(os.path.join(folder, 'payload', 'apapfp_code.bin'), 'rb').read() and data2 == open(os.path.join(folder, 'payload', 'apapfp_second_area.bin'), 'rb').read()
        regions = {r['id']: r for r in json.load(open(os.path.join(folder, 'patch.json'), encoding='utf-8'))['regions']}
        bad = [rid for rid, site, name in v['hooks'] if enc_bl(site, sym[name]).hex() != regions[rid]['new']]
        bad += [rid for rid, name in v['pointers'] if struct.pack('<I', sym[name] | 1).hex() != regions[rid]['new']]
        ok &= same and not bad
        print('variant %-9s %d unit(s): %d bytes at 0x%08X-0x%08X, sha1 %s ; second area %d bytes at 0x%08X' % (sub, len(v['units']), len(data), CODE, CODE + len(data) - 1, hashlib.sha1(data).hexdigest(), len(data2), AREA2))
        print('  payload %s; %d hook instructions and %d pointers %s' % ('IDENTICAL to the stored one' if same else 'DIFFERENT', len(v['hooks']), len(v['pointers']),
                                                                         'match patch.json' if not bad else 'MISMATCH ' + ' '.join(bad)))
    print('RESULT: %s' % ('OK' if ok else 'MISMATCH'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
