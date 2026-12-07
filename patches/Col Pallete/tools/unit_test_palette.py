# -*- coding: utf-8 -*-
"""Unit test of the Col. Palette hooks in Unicorn.

    python unit_test_palette.py <image.bin> [<image.bin> ...]        (patched or not: detected from the image)

1. Boot palette.  Runs the REAL tail of the menu controller init (0x0806E2BA .. 0x0806B2A2) with the variable
   reader 0x08066FC6 replaced by a stub.  Expected: the variable read is 0x023C in a patched image (0x025B in an
   unpatched one) and the value read is stored as the palette index (RAM 0x6800BC14).
2. Colour lookups.  Runs the REAL lookups 0x0806B258 / 0x0806B266 / 0x0806B276 / 0x0806B286 with the palette index
   0 and 1.  Expected: the address returned moves by 0x54 (one palette) and the highlight colours read through it
   are the standard ones (CC9900, 533900) for 0 and the For Her ones (B689BB, 4E274C) for 1.
3. Menu hook (patched images).  The two calls that append the Airplane Mode item (0x08061708, 0x08061914) must go
   to one routine.  It is run with stubs for the item constructor, the allocator and the list append; the block
   copy is the REAL firmware routine.  Expected: constructor called with (0x023C, 0); the new item gets a private
   copy of the 31-entry method table whose only changed entry is 19; the list receives the new item first and the
   Airplane Mode item second; r4-r11 and sp preserved.  Degraded cases: no item (constructor returns 0) -> only
   Airplane Mode is appended; no memory for the table -> the item is appended with the factory table; item of
   another class -> appended untouched.
4. Leave-edit method (patched images).  Runs the routine stored in entry 19 with stubs for the variable reader and
   for the factory method 0x08065BF0; the palette setter is the REAL one.  Expected: reads variable 0x023C, stores
   its value as the palette index BEFORE the factory method runs, and the factory method receives the item.
Prints PASS/FAIL per case; exit code 0 only if every case passes.  Needs the unicorn Python package."""
import os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
BASE = 0x08000000
SITES = [0x08061708, 0x08061914]
ADD, CTOR, MALLOC, GETVAR, SETPAL, LEAVE = 0x08064E8C, 0x08065D54, 0x08063D5C, 0x08066FC6, 0x0806B29E, 0x08065BF0
VTABLE, VLEN, SLOT = 0x080F3714, 31, 19
PAL_RAM, PAL_TABLE = 0x6800BC14, 0x080F26F8
SP, RET, LIST, NEXT, ITEM, HEAP = 0x2001F000, 0x08000100, 0x20001000, 0x20001100, 0x20002000, 0x20003000
CALLEE = [UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11]
SCRATCH = (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12)


def bl_target(d, addr):
    h, l = struct.unpack('<HH', d[addr - BASE:addr - BASE + 4])
    if (h & 0xF800) != 0xF000 or (l & 0xD000) != 0xD000: return None
    s = (h >> 10) & 1; j1 = (l >> 13) & 1; j2 = (l >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: imm -= 1 << 25
    return addr + 4 + imm


def machine(d):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, d)
    uc.mem_map(0x20000000, 0x20000); uc.mem_map(0x6800B000, 0x1000)
    uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1)
    for i, r in enumerate(CALLEE): uc.reg_write(r, 0xC0DE0000 + i)
    return uc


def ret(u, r0=None):
    if r0 is not None: u.reg_write(UC_ARM_REG_R0, r0)
    for r in SCRATCH: u.reg_write(r, 0xBAD0BAD0)
    u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))


def clean(uc):
    return uc.reg_read(UC_ARM_REG_SP) == SP and all(uc.reg_read(r) == 0xC0DE0000 + i for i, r in enumerate(CALLEE))


def finish(uc, start, stop=RET, count=2000):
    uc.emu_start(start | 1, stop, count=count)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == stop, 'did not reach the end: pc=%08X' % uc.reg_read(UC_ARM_REG_PC)


def boot_palette(d, value):
    uc = machine(d); st = {'reads': []}
    uc.mem_write(SP, struct.pack('<4I', 0x11111111, 0xC0DE0000, 0xC0DE0001, RET | 1))   # frame popped at 0x0806E2C2: r1, r4, r5, lr
    def code(u, addr, size, _):
        if addr == GETVAR: st['reads'].append(u.reg_read(UC_ARM_REG_R0)); ret(u, value)
    uc.hook_add(UC_HOOK_CODE, code)
    uc.mem_write(PAL_RAM, struct.pack('<I', 0xEEEEEEEE))
    uc.emu_start(0x0806E2BA | 1, RET, count=200)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET
    return st['reads'], struct.unpack('<I', uc.mem_read(PAL_RAM, 4))[0]


def lookup(d, fn, index, arg):
    uc = machine(d); uc.mem_write(PAL_RAM, struct.pack('<I', index)); uc.reg_write(UC_ARM_REG_R0, arg)
    finish(uc, fn)
    return uc.reg_read(UC_ARM_REG_R0)


def menu_hook(d, hook, ctor_ret, malloc_ret, vtable=VTABLE):
    uc = machine(d); st = {'ctor': [], 'malloc': [], 'add': []}
    uc.mem_write(ITEM, struct.pack('<I', vtable)); uc.mem_write(HEAP, b'\xEE' * (VLEN * 4 + 8))
    uc.reg_write(UC_ARM_REG_R0, LIST); uc.reg_write(UC_ARM_REG_R1, NEXT)
    def code(u, addr, size, _):
        if addr == CTOR: st['ctor'].append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))); ret(u, ctor_ret)
        elif addr == MALLOC: st['malloc'].append(u.reg_read(UC_ARM_REG_R0)); ret(u, malloc_ret)
        elif addr == ADD: st['add'].append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))); ret(u)
    uc.hook_add(UC_HOOK_CODE, code)
    finish(uc, hook)
    return st, struct.unpack('<I', uc.mem_read(ITEM, 4))[0], struct.unpack('<%dI' % (VLEN + 2), uc.mem_read(HEAP, VLEN * 4 + 8)), clean(uc)


def leave_edit(d, fn, value):
    uc = machine(d); st = {'reads': [], 'leave': []}
    uc.mem_write(PAL_RAM, struct.pack('<I', 0xEEEEEEEE)); uc.reg_write(UC_ARM_REG_R0, ITEM)
    def code(u, addr, size, _):
        if addr == GETVAR: st['reads'].append(u.reg_read(UC_ARM_REG_R0)); ret(u, value)
        elif addr == LEAVE:
            st['leave'].append((u.reg_read(UC_ARM_REG_R0), struct.unpack('<I', u.mem_read(PAL_RAM, 4))[0])); ret(u)
    uc.hook_add(UC_HOOK_CODE, code)
    finish(uc, fn)
    return st, struct.unpack('<I', uc.mem_read(PAL_RAM, 4))[0], clean(uc)


if len(sys.argv) < 2:
    raise SystemExit('usage: unit_test_palette.py <image.bin> [<image.bin> ...]')
ok = True
def line(good, text):
    global ok
    ok &= bool(good); print('  %-4s %s' % ('PASS' if good else 'FAIL', text))
for p in sys.argv[1:]:
    d = open(p, 'rb').read(); nm = os.path.basename(p)
    tg = {bl_target(d, s) for s in SITES}
    patched = tg != {ADD}
    print('%s\n  %s image' % (nm[:120], 'patched' if patched else 'unpatched'))
    want = 0x23C if patched else 0x25B
    for v in (0, 1):
        reads, idx = boot_palette(d, v)
        line(reads == [want] and idx == v, 'boot palette: variable read %s (expected 0x%X), value %d -> palette index %d' % ([hex(x) for x in reads], want, v, idx))
    orig = struct.unpack('<%dI' % VLEN, d[VTABLE - BASE:VTABLE - BASE + VLEN * 4])
    for idx, c1, c2 in ((0, 0xCC9900, 0x533900), (1, 0xB689BB, 0x4E274C)):
        base = PAL_TABLE + 0x54 * idx
        got = [lookup(d, 0x0806B258, idx, 0), lookup(d, 0x0806B266, idx, 0), lookup(d, 0x0806B276, idx, 0), lookup(d, 0x0806B286, idx, 0), lookup(d, 0x0806B286, idx, 1)]
        exp = [base, base + 0x1C, base + 0x38, base, base + 0x1C]
        cols = struct.unpack('<21I', d[got[0] - BASE:got[0] - BASE + 0x54])
        line(got == exp and cols[9] == c1 and cols[11] == c2 and cols[14] == c2,
             'colour lookups with palette index %d: table at 0x%08X, highlight colours %06X %06X' % (idx, got[0], cols[9], cols[11]))
    if not patched: continue
    one = len(tg) == 1 and None not in tg
    line(one, 'the 2 Airplane Mode appends go to: %s' % ', '.join('0x%08X' % t if t else '?' for t in sorted(tg, key=lambda x: x or 0)))
    if not one: continue
    hook = tg.pop()
    st, vt, heap, cl = menu_hook(d, hook, ITEM, HEAP)
    new19 = heap[SLOT]
    same = all(heap[i] == orig[i] for i in range(VLEN) if i != SLOT)
    line(st['ctor'] == [(0x23C, 0)] and st['malloc'] == [VLEN * 4] and st['add'] == [(LIST, ITEM), (LIST, NEXT)] and vt == HEAP and same
         and new19 != orig[SLOT] and heap[VLEN] == 0xEEEEEEEE and cl,
         'menu hook: ctor%s, table copy of %d B at 0x%08X, entry 19 0x%08X -> 0x%08X, other 30 entries equal, appends %s, registers preserved %s'
         % (['(0x%X, %d)' % c for c in st['ctor']], st['malloc'][0] if st['malloc'] else 0, vt, orig[SLOT], new19, ['0x%08X' % a[1] for a in st['add']], cl))
    line(orig[SLOT] == (LEAVE | 1), 'factory method table entry 19 is 0x%08X (expected 0x%08X)' % (orig[SLOT], LEAVE | 1))
    st2, vt2, heap2, cl2 = menu_hook(d, hook, 0, HEAP)
    line(st2['add'] == [(LIST, NEXT)] and st2['malloc'] == [] and cl2, 'menu hook, constructor returns 0: only Airplane Mode appended %s' % ['0x%08X' % a[1] for a in st2['add']])
    st3, vt3, heap3, cl3 = menu_hook(d, hook, ITEM, 0)
    line(st3['add'] == [(LIST, ITEM), (LIST, NEXT)] and vt3 == VTABLE and cl3, 'menu hook, no memory for the table: item appended with the factory table 0x%08X' % vt3)
    st4, vt4, heap4, cl4 = menu_hook(d, hook, ITEM, HEAP, vtable=0x080F3000)
    line(st4['add'] == [(LIST, ITEM), (LIST, NEXT)] and vt4 == 0x080F3000 and st4['malloc'] == [] and cl4, 'menu hook, item of another class: appended untouched (table 0x%08X)' % vt4)
    for v in (0, 1):
        st5, idx, cl5 = leave_edit(d, new19 & ~1, v)
        line(st5['reads'] == [0x23C] and idx == v and st5['leave'] == [(ITEM, v)] and cl5,
             'leave-edit method: variable read %s, value %d -> palette index %d set before the factory method, which got item 0x%08X; registers preserved %s'
             % ([hex(x) for x in st5['reads']], v, idx, st5['leave'][0][0] if st5['leave'] else 0, cl5))
print('RESULT: %s' % ('ALL PASSED' if ok else 'FAILED'))
sys.exit(0 if ok else 1)
