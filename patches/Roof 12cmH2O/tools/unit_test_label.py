# -*- coding: utf-8 -*-
"""Unit test of the label-by-unit hooks (roof_label_id_hook and roof_title_id_hook) in Unicorn.

    python unit_test_label.py <image.bin> [<image.bin> ...]        (patched or not: detected from the image)

Item name.  The factory code fetches the name string of a variable with bl 0x08066C6E at eight places.  In a
patched image the test checks that the eight calls go to one and the same routine, then runs the REAL routine
with 0x08066C6E replaced by a stub that returns the chosen name string id.
Page title.  The heading draw routine loads its string id at 0x0806E8BA (ldrsh.w r1,[r4,#8]).  The test runs the
REAL instruction found there (the load, or the bl to roof_title_id_hook) with r4 pointing at a heading that holds
the chosen id.
In both tests the variable reader 0x08066FC6 is a stub that returns the chosen Press. Units value.
Expected in a patched image: 184 and 185 become 184 with cmH2O and 185 with hPa; any other id is returned unchanged
and Press. Units is not read.  Expected in an unpatched image: the title id is returned unchanged.
Prints a table with PASS/FAIL per case; exit code 0 only if every case passes.  Needs the unicorn Python package."""
import os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
BASE = 0x08000000
SITES = [0x0806462A, 0x08067A6C, 0x08067F4A, 0x08067FA6, 0x0806810A, 0x08068142, 0x0806849C, 0x0806E666]
TITLE_SITE = 0x0806E8BA
NAME_FN, GETVAR, SP, RET, ITEM = 0x08066C6E, 0x08066FC6, 0x2001F000, 0x08000100, 0x20002000


def bl_target(d, addr):
    h, l = struct.unpack('<HH', d[addr - BASE:addr - BASE + 4])
    if (h & 0xF800) != 0xF000 or (l & 0xD000) != 0xD000: return None
    s = (h >> 10) & 1; j1 = (l >> 13) & 1; j2 = (l >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: imm -= 1 << 25
    return addr + 4 + imm


def run(d, start, stop, name_id, units, item_id=None):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, d)
    uc.mem_map(0x20000000, 0x20000)
    uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1)
    uc.reg_write(UC_ARM_REG_R4, ITEM); uc.reg_write(UC_ARM_REG_R0, 0x20001000); uc.reg_write(UC_ARM_REG_R1, 0x11111111)
    if item_id is not None: uc.mem_write(ITEM + 8, struct.pack('<H', item_id & 0xFFFF))
    st = {'reads': [], 'names': 0}
    def code(u, addr, size, _):
        if addr == NAME_FN:
            st['names'] += 1
            u.reg_write(UC_ARM_REG_R0, name_id)
            for r in (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12): u.reg_write(r, 0xBAD0BAD0)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
        elif addr == GETVAR:
            st['reads'].append(u.reg_read(UC_ARM_REG_R0))
            u.reg_write(UC_ARM_REG_R0, units)
            for r in (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12): u.reg_write(r, 0xBAD0BAD0)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    uc.hook_add(UC_HOOK_CODE, code)
    uc.emu_start(start | 1, stop, count=300)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == stop, 'did not reach the end: pc=%08X' % uc.reg_read(UC_ARM_REG_PC)
    return uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_SP), uc.reg_read(UC_ARM_REG_R4), st


def s32(x): return x - (1 << 32) if x & 0x80000000 else x
# (id, Press. Units) -> expected id in a patched image, expected variable reads
CASES = [(184, 0, 184, [0x28C]), (184, 1, 185, [0x28C]), (184, 3, 185, [0x28C]), (185, 0, 184, [0x28C]), (185, 1, 185, [0x28C]),
         (19, 0, 19, []), (19, 1, 19, []), (72, 1, 72, []), (186, 1, 186, []), (0, 1, 0, [])]
TITLE_EXTRA = [(-1, 1, -1, [])]
if len(sys.argv) < 2:
    raise SystemExit('usage: unit_test_label.py <image.bin> [<image.bin> ...]')
ok = True
for p in sys.argv[1:]:
    d = open(p, 'rb').read(); nm = os.path.basename(p)
    tg = {bl_target(d, s) for s in SITES}
    patched = tg != {NAME_FN}
    print('%s\n  %s image' % (nm[:110], 'patched' if patched else 'unpatched'))
    if patched:
        one = len(tg) == 1 and None not in tg
        print('  the 8 name-string calls go to: %s  %s' % (', '.join('0x%08X' % t if t else '?' for t in sorted(tg, key=lambda x: x or 0)), 'PASS' if one else 'FAIL'))
        ok &= one
        if one:
            hook = tg.pop()
            print('  item name:  id  units ->  id  expected  Press. Units reads  sp ok  r4 ok')
            for name_id, units, exp, reads in CASES:
                r0, _, sp, r4, st = run(d, hook, RET, name_id, units)
                good = r0 == exp and st['reads'] == reads and sp == SP and r4 == ITEM and st['names'] == 1
                ok &= good
                print('            %4d  %5d    %4d  %8d  %-18s  %-5s  %-5s  %s' % (name_id, units, r0, exp, [hex(x) for x in st['reads']], sp == SP, r4 == ITEM, 'PASS' if good else 'FAIL'))
    print('  page title: id  units ->  id  expected  Press. Units reads  sp ok  r4 ok')
    for item_id, units, exp, reads in CASES + TITLE_EXTRA:
        if not patched: exp, reads = item_id, []
        _, r1, sp, r4, st = run(d, TITLE_SITE, TITLE_SITE + 4, 0, units, item_id)
        good = s32(r1) == exp and st['reads'] == reads and sp == SP and r4 == ITEM and st['names'] == 0
        ok &= good
        print('            %4d  %5d    %4d  %8d  %-18s  %-5s  %-5s  %s' % (item_id, units, s32(r1), exp, [hex(x) for x in st['reads']], sp == SP, r4 == ITEM, 'PASS' if good else 'FAIL'))
print('RESULT: %s' % ('ALL PASSED' if ok else 'FAILED'))
sys.exit(0 if ok else 1)
