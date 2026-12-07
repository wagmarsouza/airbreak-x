# -*- coding: utf-8 -*-
"""Unit test of the apnoea-response ceiling (0x080B9A1A..0x080B9A2E) in Unicorn, for unpatched and patched images.

    python unit_test_ceiling.py <image.bin> [<image.bin> ...]

Runs the REAL instructions of each image: the load of therapy integer variable 0x0C (or the bl to roof_ceiling_hook),
the cmp, the itee block and the add.  The firmware variable reader (0x08066FC6) is replaced by a stub that returns the
chosen setting and overwrites s0/s1/r1-r3/r12, to show that the hook preserves the caller's s0.
Prints a table with PASS/FAIL per case; exit code 0 only if every case passes.  Needs the unicorn Python package."""
import os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
IMG = []
for _p in sys.argv[1:]:
    _d = open(_p, 'rb').read()
    IMG.append((os.path.basename(_p)[:40], _p, _d[0xB9A1A:0xB9A1E] != bytes.fromhex('03980068')))
if not IMG:
    raise SystemExit('usage: unit_test_ceiling.py <image.bin> [<image.bin> ...]   (patched or not: detected from the bytes at 0x080B9A1A)')
START, STOP, GETVAR, SP, FLAGP = 0x080B9A1A, 0x080B9A2E, 0x08066FC6, 0x2001F000, 0x20001000
f2u = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
u2f = lambda x: struct.unpack('<f', struct.pack('<I', x & 0xFFFFFFFF))[0]

def run(path, flag, setting, s0):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(0x08000000, 0x100000); uc.mem_write(0x08000000, open(path, 'rb').read())
    uc.mem_map(0x20000000, 0x20000)
    uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    uc.reg_write(UC_ARM_REG_SP, SP)
    uc.mem_write(SP + 0xC, struct.pack('<I', FLAGP)); uc.mem_write(FLAGP, struct.pack('<I', flag))
    uc.mem_write(SP + 0x28, struct.pack('<I', FLAGP + 0x10))          # used after the tested range; set only so it is valid
    uc.reg_write(UC_ARM_REG_S0, f2u(s0)); uc.reg_write(UC_ARM_REG_S18, f2u(20.0)); uc.reg_write(UC_ARM_REG_S16, f2u(-1.0))
    uc.reg_write(UC_ARM_REG_LR, 0xDEAD0001)
    st = {'calls': [], 'n': 0}
    def hook(u, addr, size, _):
        st['n'] += 1
        if addr == GETVAR:
            st['calls'].append(u.reg_read(UC_ARM_REG_R0))
            u.reg_write(UC_ARM_REG_R0, setting)
            for r in (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12): u.reg_write(r, 0xBAD0BAD0)
            u.reg_write(UC_ARM_REG_S0, f2u(99.0)); u.reg_write(UC_ARM_REG_S1, f2u(77.0))   # clobber the caller's operand
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(START | 1, STOP, count=200)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == STOP, 'did not reach the end of the tested range: pc=%08X' % uc.reg_read(UC_ARM_REG_PC)
    return u2f(uc.reg_read(UC_ARM_REG_S16)), uc.reg_read(UC_ARM_REG_SP), st['calls'], st['n']

# (For Her flag, Roof setting, caller's s0) -> expected ceiling (unpatched, patched)
CASES = [(1, 1, 0.0, 12.0, 12.0), (1, 0, 0.0, 12.0, 20.0), (0, 1, 0.0, 20.0, 20.0), (0, 0, 0.0, 20.0, 20.0),
         (1, 1, 1.5, 13.5, 13.5), (1, 0, 1.5, 13.5, 20.0), (1, 7, 0.0, 12.0, 12.0)]
ok = True
print('%-24s flag setting s0  ceil  expected  variable reads   sp ok  instr' % 'image')
for name, path, patched in IMG:
    for flag, setting, s0, exp_orig, exp_pat in CASES:
        got, sp, calls, n = run(path, flag, setting, s0)
        exp = exp_pat if patched else exp_orig
        exp_calls = ([0x238] if (patched and flag == 1) else [])
        good = abs(got - exp) < 1e-6 and sp == SP and calls == exp_calls
        ok &= good
        print('%-24s %4d %6d %4.1f %5.1f %8.1f  %-15s  %-5s %5d  %s' % (name, flag, setting, s0, got, exp, [hex(c) for c in calls], sp == SP, n, 'PASS' if good else 'FAIL'))
print('RESULT: %s' % ('ALL PASSED' if ok else 'FAILED'))
sys.exit(0 if ok else 1)
