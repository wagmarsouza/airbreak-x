#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the injected code of the Sd_Relief package from src/sdrelief.c and compare it with the stored payload and with patch.json.

    python src/build_payload.py            (run from anywhere; needs arm-none-eabi-gcc on the PATH)

The code is linked at 0x0803BE00. The one address that depends on the input image is `sr_chain_epr`: the routine the
pointer at 0x080F886C held (the pass routine of the APAP Lowenstein package of 2026-11-21, 0x0803E549)."""
import hashlib, json, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)
AREA = 0x0803BE00; AREA_END = 0x0803C000; SLOT_EPR = 0x080F886C
SYMS = {'fw_variable_get': 0x08066FC7, 'fw_ivars': 0x2000E750, 'sr_chain_epr': 0x0803E549}


def region(pj, rid):
    for r in pj['regions']:
        if r['id'] == rid: return r
    raise SystemExit('patch.json has no region ' + rid)


if __name__ == '__main__':
    tmp = tempfile.mkdtemp(prefix='sr_bp_')
    ld = os.path.join(tmp, 'sr.ld'); elf = os.path.join(tmp, 'sr.elf'); binp = os.path.join(tmp, 'sr.bin'); obj = os.path.join(tmp, 'sr.o')
    with open(ld, 'w', newline='\n') as f:
        f.write('SECTIONS { . = 0x%08X; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }\n' % AREA)
    common = ['arm-none-eabi-gcc', '-mcpu=cortex-m4', '-mthumb', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib',
              '-nostartfiles', '-Wall', '-Wextra', '-Werror', '-Wdouble-promotion', '-fno-asynchronous-unwind-tables', '-fno-unwind-tables']
    subprocess.check_call(common + ['-c', '-o', obj, os.path.join(HERE, 'sdrelief.c')])
    subprocess.check_call(common + ['-Wl,-T,' + ld.replace(os.sep, '/'), '-Wl,--build-id=none'] + ['-Wl,--defsym=%s=0x%08X' % kv for kv in SYMS.items()] + ['-o', elf, obj])
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', elf, binp])
    sym = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.check_output(['arm-none-eabi-nm', '-n', elf]).decode().splitlines() if len(l.split()) == 3}
    code = open(binp, 'rb').read(); stored = open(os.path.join(PKG, 'payload', 'sdrelief_code.bin'), 'rb').read()
    pj = json.load(open(os.path.join(PKG, 'patch.json'), encoding='utf-8'))
    pc = region(pj, 'payload_code'); pp = region(pj, 'epr_step_pointer')
    print('sr_epr_step 0x%08X ; %d bytes at 0x%08X-0x%08X, sha1 %s' % (sym['sr_epr_step'], len(code), AREA, AREA + len(code) - 1, hashlib.sha1(code).hexdigest()))
    ok = code == stored and AREA + len(code) <= AREA_END and int(pc['address'], 16) == AREA and pc['length'] == len(code)
    ptr = struct.pack('<I', sym['sr_epr_step'] | 1).hex()
    txt = json.dumps(pp)
    ok = ok and int(pp['address'], 16) == SLOT_EPR and ptr in txt.replace(' ', '').lower()
    print('  payload %s the stored one; the pointer written at 0x%08X is 0x%08X (%s in patch.json)' % ('IDENTICAL to' if code == stored else 'DIFFERENT from', SLOT_EPR, sym['sr_epr_step'] | 1,
                                                                                              'found' if ptr in txt.replace(' ', '').lower() else 'NOT found'))
    print('RESULT: %s' % ('OK' if ok else 'FAILED'))
    sys.exit(0 if ok else 1)
