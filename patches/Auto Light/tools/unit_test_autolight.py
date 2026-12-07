#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit test of the Auto Light patch: the firmware's display time-out routine (0x0807A112) is run in Unicorn from each
image given, with the instructions of the image (including the injected al_timeout_gate when the image has it).

    python unit_test_autolight.py <image> [<image> ...]

Only three firmware routines are replaced by Python stand-ins, because they need the running system:
  variable_get_by_id 0x08066FC6  -> value from a table set by each test (ZBO 0x25C, RXW 0x23F; var 0x9E = 1)
  timer expired?     0x0806D002  -> always "yes" (the time-out has run out)
  0x08067466                     -> 0
The routine is called with a display object whose state byte is 0 (lit) or 1 (dimmed). What is observed is where it
goes: 0x0807A080 (dim), 0x0807A058 (switch off) or a plain return (nothing happens).
Expected, for an image WITHOUT the patch: only ZBO = 1 stops the time-out.
Expected, for an image WITH the patch: ZBO = 1 or Auto Light = Off (RXW = 1) stops it; Auto Light = On behaves as before.
"""
import struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC

FLASH = 0x08000000; RAM = 0x20000000; CTX = 0x20001000; RET = 0x20010000
ROUTINE = 0x0807A112; GATE_SITE = 0x0807A120
VAR_GET = 0x08066FC6; TIMER_EXPIRED = 0x0806D002; PRED = 0x08067466
DIM = 0x0807A080; OFF = 0x0807A058
ZBO = 0x25C; RXW = 0x23F


def bl_target(img, addr):
    h, l = struct.unpack('<HH', img[addr - FLASH:addr - FLASH + 4])
    s = (h >> 10) & 1; j1 = (l >> 13) & 1; j2 = (l >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: imm -= 1 << 25
    return addr + 4 + imm


def run(img, state, phase, zbo, rxw):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(FLASH, 0x100000); uc.mem_write(FLASH, img)
    uc.mem_map(RAM, 0x20000)
    uc.mem_write(CTX, bytes([state, phase]) + bytes(0x60))
    values = {ZBO: zbo, RXW: rxw, 0x9E: 1}
    seen = {'where': 'return', 'asked': []}

    def hook(u, addr, size, _):
        if addr == VAR_GET:
            vid = u.reg_read(UC_ARM_REG_R0); seen['asked'].append(vid)
            u.reg_write(UC_ARM_REG_R0, values.get(vid, 0)); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        elif addr == TIMER_EXPIRED:
            u.reg_write(UC_ARM_REG_R0, 1); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        elif addr == PRED:
            u.reg_write(UC_ARM_REG_R0, 0); u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
        elif addr == DIM:
            seen['where'] = 'dim'; u.emu_stop()
        elif addr == OFF:
            seen['where'] = 'off'; u.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.reg_write(UC_ARM_REG_SP, RAM + 0x8000); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, CTX)
    uc.emu_start(ROUTINE | 1, RET, count=2000)
    return seen['where'], seen['asked']


def main():
    ok_all = True
    for path in sys.argv[1:]:
        img = open(path, 'rb').read()
        patched = bl_target(img, GATE_SITE) != VAR_GET
        print('%s\n  call at 0x%08X goes to 0x%08X: %s' % (path.replace('\\', '/').split('/')[-1], GATE_SITE, bl_target(img, GATE_SITE),
                                                           'PATCHED (al_timeout_gate)' if patched else 'not patched (variable_get_by_id)'))
        # (description, state, phase, ZBO, RXW, expected without patch, expected with patch)
        tests = [('lit, time-out elapsed, ZBO 0, Auto Light On ', 0, 1, 0, 0, 'dim', 'dim'),
                 ('lit, time-out elapsed, ZBO 0, Auto Light Off', 0, 1, 0, 1, 'dim', 'return'),
                 ('lit, time-out elapsed, ZBO 1, Auto Light On ', 0, 1, 1, 0, 'return', 'return'),
                 ('lit, time-out elapsed, ZBO 1, Auto Light Off', 0, 1, 1, 1, 'return', 'return'),
                 ('lit, short time-out (phase 3), Auto Light On ', 0, 3, 0, 0, 'dim', 'dim'),
                 ('lit, short time-out (phase 3), Auto Light Off', 0, 3, 0, 1, 'dim', 'return'),
                 ('lit, no time-out policy (phase 0), On        ', 0, 0, 0, 0, 'return', 'return'),
                 ('dimmed, 3 s elapsed, Auto Light On          ', 1, 1, 0, 0, 'off', 'off'),
                 ('dimmed, 3 s elapsed, Auto Light Off         ', 1, 1, 0, 1, 'off', 'return'),
                 ('already off (state 2)                       ', 2, 1, 0, 0, 'return', 'return')]
        for desc, state, phase, zbo, rxw, exp_plain, exp_patched in tests:
            where, asked = run(img, state, phase, zbo, rxw)
            exp = exp_patched if patched else exp_plain
            ok = where == exp; ok_all &= ok
            print('  %s  %s -> %-6s (expected %-6s)  variables read: %s' % ('PASS' if ok else 'FAIL', desc, where, exp, ' '.join('0x%X' % v for v in asked) or '-'))
    print('RESULT: %s' % ('ALL PASSED' if ok_all else 'FAILURES'))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
