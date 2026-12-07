#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit test of the Res Run Hours patch, run in Unicorn with the instructions of the image given.

    python unit_test_reshour.py <image> [--ram <snapshot.bin>]

Part A needs a copy of the device RAM (0x20000000, 128 KiB) taken while the firmware is running, for example with the
emulator option --dump-ram-path. With it, the injected rh_leave_edit runs together with the firmware's own variable
routines (variable_get_by_id, variable_set_by_id and the numeric setter 0x08066EB2, none of them replaced). The three
run-hour meters and one bystander (HOU, the patient's "Used Hrs") are first loaded with non-zero values.
  choice No  : nothing changes
  choice Yes : MHR, MHS and MHU become 0, HOU keeps its value, the choice goes back to No, and bit 3 of the
               bit-field variable 0x0206 is set (the request for the "Complete" window)
Only one routine is replaced by a stand-in, the factory "leave editing" method 0x08065BF0, which needs the display.

Part D (also needs the RAM copy) runs the factory notification manager of variable 0x026E (constructor 0x08072194,
none of its routines replaced) around rh_leave_edit:
  before Yes        : the manager finds nothing to show
  after Yes         : it finds notification 4 and, asked to show it, writes 4 to variable 0x026E
  after OK          : (the window writes 0x026E = 0 and 0x026F = 1) the manager clears bit 3 and has nothing to show
It also reads record 4 of the notification table of that variable from the image: title "Complete" (string 157),
the tick icon of the factory "Data erased" window, and the new text.

Part B runs rh_menu_hook with stand-ins for the routines that create and append list items, and checks the order of
the two appends and the private method table (factory table with entries 19 and 24 replaced).

Part C runs rh_draw_value with stand-ins and checks which icon is drawn.

An image without the patch is reported as such: the payload area is erased and the call at 0x08062858 still goes to
scrollbar_add_item, so nothing in it writes the meters from the menu.
"""
import struct, sys
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC)

FLASH = 0x08000000; RAM = 0x20000000; RAM_LEN = 0x80000; BITBAND = 0x22000000
RET = 0x2007F000; SP = 0x2007E000; SCRATCH = 0x20070000
HOOK_SITE = 0x08062858; ADD_ITEM = 0x08064E8C
RH_LEAVE_EDIT = 0x0803FB00; RH_DRAW_VALUE = 0x0803FB6C; RH_MENU_HOOK = 0x0803FB9C
OLD_MENU_HOOK = 0x0803FB6C                    # build without the "Complete" window (before 2026-11-16)
PAYLOAD_LEN = 248
DUE_VAR_INDEX = 9; DUE_BIT = 3                # bit-field variable 0x0206
NOTE_VAR = 0x026E; ACK_VAR = 0x026F
MGR_CTOR = 0x08072194; MGR_VTABLE = 0x080F7604
NOTE_TABLE = 0x080D37B0; DATA_ERASED_REC = 0x080D3550
STRING_DIR = 0x08004260
MALLOC = 0x08063D5C; TEXT_OR_FLOAT = 0x08065D54; VAR_GET = 0x08066FC6; VAR_SET = 0x08066E7E; NUM_SET = 0x08066EB2
OPTION_LEAVE_EDIT = 0x08065BF0; DRAW_ICON_RIGHT = 0x0806E3E8
OPTION_VTABLE = 0x080F3714; VT_LEN = 31
ICON_ENABLED = 0x080F5280; ICON_DISABLED = 0x080F3E54
RH_VAR = 0x023E
METERS = (('MHR', 0xBD, 1234 * 3600), ('MHS', 0xBE, 100 * 3600), ('MHU', 0xBF, 2000 * 3600))
HOU = ('HOU', 0x11D, 1000 * 3600)


def value_addr(index): return 0x20009688 + 8 * index + 4


def bl_target(img, addr):
    h, l = struct.unpack('<HH', img[addr - FLASH:addr - FLASH + 4])
    s = (h >> 10) & 1; j1 = (l >> 13) & 1; j2 = (l >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: imm -= 1 << 25
    return addr + 4 + imm


def machine(img, ram=None):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(FLASH, 0x100000); uc.mem_write(FLASH, img)
    uc.mem_map(RAM, RAM_LEN)
    if ram: uc.mem_write(RAM, ram)
    for base, size in ((0x10000000, 0x100000), (0x40000000, 0x100000), (0x60000000, 0x10000000), (0xE0000000, 0x100000)):
        uc.mem_map(base, size)
    # Bit-band alias of the SRAM (Cortex-M4): word 0x22000000 + 32 * byte offset + 4 * bit is bit <bit> of the byte at
    # 0x20000000 + byte offset. The firmware sets and clears the bits of its bit-field variables through it (0x0807A8C4).
    uc.mem_map(BITBAND, 0x400000)

    def bb_write(u, access, addr, size, value, _):
        off = addr - BITBAND; target = RAM + (off >> 5); bit = (off >> 2) & 7
        b = u.mem_read(target, 1)[0]
        u.mem_write(target, bytes([(b | (1 << bit)) if (value & 1) else (b & ~(1 << bit) & 0xFF)]))

    def bb_read(u, access, addr, size, value, _):
        off = addr - BITBAND; target = RAM + (off >> 5); bit = (off >> 2) & 7
        u.mem_write(addr & ~3, struct.pack('<I', (u.mem_read(target, 1)[0] >> bit) & 1))

    uc.hook_add(UC_HOOK_MEM_WRITE, bb_write, begin=BITBAND, end=BITBAND + 0x400000 - 1)
    uc.hook_add(UC_HOOK_MEM_READ, bb_read, begin=BITBAND, end=BITBAND + 0x400000 - 1)
    return uc


def call(uc, addr, *args, stubs=None, count=2000000):
    """Run the routine at addr. stubs = {address: function(uc) -> return value or None}; a stand-in returns to its caller."""
    stubs = stubs or {}

    def on_code(u, a, size, _):
        f = stubs.get(a)
        if f is not None:
            r = f(u)
            if r is not None: u.reg_write(UC_ARM_REG_R0, r & 0xFFFFFFFF)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)

    h = uc.hook_add(UC_HOOK_CODE, on_code)
    for i, v in enumerate(args): uc.reg_write((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)[i], v & 0xFFFFFFFF)
    uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1)
    try:
        uc.emu_start(addr | 1, RET, count=count)
    finally:
        uc.hook_del(h)
    assert uc.reg_read(UC_ARM_REG_PC) == RET, 'routine 0x%08X did not return (pc 0x%08X)' % (addr, uc.reg_read(UC_ARM_REG_PC))
    return uc.reg_read(UC_ARM_REG_R0)


def u32(uc, a): return struct.unpack('<I', uc.mem_read(a, 4))[0]


def part_a(img, ram):
    print('Part A: rh_leave_edit with the firmware\'s own variable routines, on a RAM snapshot')
    ok = True
    uc = machine(img, ram)                                   # where the firmware keeps the choice variable itself
    call(uc, VAR_SET, RH_VAR, 0); b0 = bytes(uc.mem_read(RAM, 0x20000))
    call(uc, VAR_SET, RH_VAR, 1); b1 = bytes(uc.mem_read(RAM, 0x20000))
    own = sorted({a & ~3 for a in range(0x20000) if b0[a] != b1[a]})
    print('  state word of the choice variable RXH (differs between No and Yes): %s' % ', '.join('0x%08X' % (RAM + a) for a in own))
    for choice, name in ((0, 'No (or Cancel)'), (1, 'Yes')):
        uc = machine(img, ram)
        for _, idx, v in METERS + (HOU,): uc.mem_write(value_addr(idx), struct.pack('<I', v))
        call(uc, VAR_SET, RH_VAR, choice)
        assert call(uc, VAR_GET, RH_VAR) == choice
        before = bytes(uc.mem_read(RAM, 0x20000))
        left = []
        writes = []
        h = uc.hook_add(UC_HOOK_MEM_WRITE, lambda u, acc, a, size, val, _: writes.append((u.reg_read(UC_ARM_REG_PC), a, size, val & 0xFFFFFFFF))
                        if RAM <= a < RAM + 0x20000 else None)
        call(uc, RH_LEAVE_EDIT, SCRATCH, stubs={OPTION_LEAVE_EDIT: lambda u: (left.append(u.reg_read(UC_ARM_REG_R0)), None)[1]})
        uc.hook_del(h)
        after = bytes(uc.mem_read(RAM, 0x20000))
        got = {n: u32(uc, value_addr(i)) for n, i, _ in METERS + (HOU,)}
        choice_after = call(uc, VAR_GET, RH_VAR)
        changed = sorted({a & ~3 for a in range(0x20000) if before[a] != after[a]})
        want = {n: (0 if choice else v) for n, _, v in METERS}; want['HOU'] = HOU[2]
        due = due_bits(uc)
        good = got == want and choice_after == 0 and left == [SCRATCH] and due == ((1 << DUE_BIT) if choice else 0)
        ok &= good
        print('  choice %-14s -> %s ; choice afterwards = %d ; factory leave-edit called %d time(s) with the item : %s' % (
            name, ' '.join('%s %d s' % (n, got[n]) for n in ('MHR', 'MHS', 'MHU', 'HOU')), choice_after, len(left), 'ok' if good else 'FAIL'))
        print('    RAM words that differ after the call: %s' % (', '.join('0x%08X %08X->%08X' % (RAM + a, struct.unpack_from('<I', before, a)[0],
              struct.unpack_from('<I', after, a)[0]) for a in changed) or 'none'))
        mw = [w for w in writes if w[1] in [value_addr(i) for _, i, _ in METERS]]
        print('    writes to the three meter words: %s' % (', '.join('pc 0x%08X [0x%08X] <- %d' % (pc, a, v) for pc, a, s, v in mw) or 'none'))
        print('    bits of variable 0x0206 afterwards: 0x%X' % due)
    return ok


def due_bits(uc):
    """Value of the bit-field variable 0x0206, read with the firmware's variable_get_by_id."""
    return call(uc, VAR_GET, 0x0206)


def part_d(img, ram):
    print('Part D: the factory notification manager of variable 0x026E, around rh_leave_edit (nothing replaced but the display routine)')
    ok = True
    rec = img[NOTE_TABLE + 48 - FLASH:NOTE_TABLE + 64 - FLASH]; model = img[DATA_ERASED_REC - FLASH:DATA_ERASED_REC + 16 - FLASH]
    num, text, title, icon, last = struct.unpack('<IHHII', rec)
    m_title, m_icon = struct.unpack_from('<H', model, 6)[0], struct.unpack_from('<I', model, 8)[0]
    good = num == 4 and title == m_title == 157 and icon == m_icon and last == 0
    ok &= good
    print('  record 4 of the table at 0x%08X: text string %d (record at 0x%08X), title string %d, icon 0x%08X ; factory "Data erased" record: title %d, icon 0x%08X : %s' % (
        NOTE_TABLE, text, STRING_DIR + 8 * text, title, icon, m_title, m_icon, 'ok' if good else 'FAIL'))
    uc = machine(img, ram)
    MGR = SCRATCH + 0x1000
    call(uc, MGR_CTOR, MGR, NOTE_VAR)
    vt = u32(uc, MGR); assert vt == MGR_VTABLE, hex(vt)
    m_due, m_show, m_tick = (u32(uc, vt + 4 * k) & ~1 for k in (2, 3, 6))      # entries 2, 3 and 6: something to show? / show / periodic pass
    call(uc, VAR_SET, RH_VAR, 0); call(uc, VAR_SET, NOTE_VAR, 0); call(uc, VAR_SET, ACK_VAR, 0)
    assert due_bits(uc) == 0, 'the RAM copy already has a reminder bit set'
    r0 = call(uc, m_due, MGR) & 0xFF
    call(uc, VAR_SET, RH_VAR, 1)
    call(uc, RH_LEAVE_EDIT, SCRATCH, stubs={OPTION_LEAVE_EDIT: lambda u: None})
    bits1 = due_bits(uc); r1 = call(uc, m_due, MGR) & 0xFF
    call(uc, m_show, MGR)
    shown = call(uc, VAR_GET, NOTE_VAR)
    good = r0 == 0 and bits1 == (1 << DUE_BIT) and r1 == 1 and shown == 4
    ok &= good
    print('  before Yes: something to show = %d ; after Yes: bits of 0x0206 = 0x%X, something to show = %d ; asked to show: variable 0x026E = %d : %s' % (
        r0, bits1, r1, shown, 'ok' if good else 'FAIL'))
    call(uc, VAR_SET, NOTE_VAR, 0); call(uc, VAR_SET, ACK_VAR, 1)          # what the OK button of the window does (0x08068CBA, 0x08068CDA)
    uc.mem_write(MGR + 4, b'\x00')                                         # the manager is showing its window
    call(uc, m_tick, MGR)
    bits2 = due_bits(uc); r2 = call(uc, m_due, MGR) & 0xFF; note = call(uc, VAR_GET, NOTE_VAR); ack = call(uc, VAR_GET, ACK_VAR)
    good = bits2 == 0 and r2 == 0 and note == 0 and ack == 0
    ok &= good
    print('  after OK (0x026E = 0, 0x026F = 1) and one pass of the manager: bits of 0x0206 = 0x%X, something to show = %d, 0x026E = %d, 0x026F = %d : %s' % (
        bits2, r2, note, ack, 'ok' if good else 'FAIL'))
    # control: No leaves everything alone
    uc = machine(img, ram)
    call(uc, MGR_CTOR, MGR, NOTE_VAR)
    call(uc, VAR_SET, RH_VAR, 0)
    call(uc, RH_LEAVE_EDIT, SCRATCH, stubs={OPTION_LEAVE_EDIT: lambda u: None})
    good = due_bits(uc) == 0 and (call(uc, m_due, MGR) & 0xFF) == 0
    ok &= good
    print('  control, choice No: bits of 0x0206 = 0x%X, nothing to show : %s' % (due_bits(uc), 'ok' if good else 'FAIL'))
    return ok


def part_b(img):
    print('Part B: rh_menu_hook (stand-ins for item creation, allocation and append)')
    LIST = SCRATCH + 0x100; NEXT = SCRATCH + 0x200; ITEM = SCRATCH + 0x300; VT = SCRATCH + 0x400
    factory = img[OPTION_VTABLE - FLASH:OPTION_VTABLE - FLASH + 4 * VT_LEN]
    ok = True
    cases = (('normal', ITEM, OPTION_VTABLE, VT), ('allocation fails', ITEM, OPTION_VTABLE, 0),
             ('item creation fails', 0, OPTION_VTABLE, VT), ('item of another class', ITEM, 0x080F3A90, VT))
    for name, item, vtab, vt in cases:
        uc = machine(img)
        uc.mem_write(ITEM, struct.pack('<I', vtab))
        appended = []; asked = []
        stubs = {TEXT_OR_FLOAT: lambda u: (asked.append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))), item)[1],
                 MALLOC: lambda u: (asked.append(('malloc', u.reg_read(UC_ARM_REG_R0))), vt)[1],
                 ADD_ITEM: lambda u: (appended.append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))), 0)[1]}
        call(uc, RH_MENU_HOOK, LIST, NEXT, stubs=stubs)
        table = u32(uc, ITEM); new = bytes(uc.mem_read(VT, 4 * VT_LEN))
        if name == 'normal':
            exp = bytearray(factory); struct.pack_into('<I', exp, 4 * 19, RH_LEAVE_EDIT | 1); struct.pack_into('<I', exp, 4 * 24, RH_DRAW_VALUE | 1)
            good = appended == [(LIST, ITEM), (LIST, NEXT)] and table == VT and new == bytes(exp) and asked == [(RH_VAR, 0), ('malloc', 4 * VT_LEN)]
            detail = 'appends: new item, then Restore Defaults ; private table = factory table with entry 19 -> 0x%08X and 24 -> 0x%08X' % (
                struct.unpack_from('<I', new, 76)[0], struct.unpack_from('<I', new, 96)[0])
        elif name == 'allocation fails':
            good = appended == [(LIST, ITEM), (LIST, NEXT)] and table == OPTION_VTABLE
            detail = 'both appended ; the item keeps the factory table'
        elif name == 'item creation fails':
            good = appended == [(LIST, NEXT)]
            detail = 'only Restore Defaults appended'
        else:
            good = appended == [(LIST, ITEM), (LIST, NEXT)] and table == vtab and ('malloc', 4 * VT_LEN) not in asked
            detail = 'both appended ; table untouched, nothing allocated'
        ok &= good
        print('  %-22s %s : %s' % (name, detail, 'ok' if good else 'FAIL %s' % appended))
    return ok


def part_c(img):
    print('Part C: rh_draw_value (stand-ins for the item methods and the icon routine)')
    ITEM = SCRATCH + 0x300; VT = SCRATCH + 0x400; M_COLOUR = SCRATCH + 0x800; M_ENABLED = SCRATCH + 0x810
    ok = True
    for enabled, icon in ((1, ICON_ENABLED), (0, ICON_DISABLED)):
        uc = machine(img)
        uc.mem_write(ITEM, struct.pack('<I', VT))
        uc.mem_write(VT + 4 * 20, struct.pack('<I', M_COLOUR | 1)); uc.mem_write(VT + 4 * 13, struct.pack('<I', M_ENABLED | 1))
        uc.mem_write(M_COLOUR, b'\x70\x47'); uc.mem_write(M_ENABLED, b'\x70\x47')
        seq = []
        stubs = {M_COLOUR: lambda u: (seq.append(('colour', u.reg_read(UC_ARM_REG_R0))), None)[1],
                 M_ENABLED: lambda u: (seq.append(('enabled?', u.reg_read(UC_ARM_REG_R0))), enabled)[1],
                 DRAW_ICON_RIGHT: lambda u: (seq.append(('icon', u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_R2))), 0)[1]}
        call(uc, RH_DRAW_VALUE, ITEM, stubs=stubs)
        good = seq == [('colour', ITEM), ('enabled?', ITEM), ('icon', ITEM, icon, 0)]
        ok &= good
        print('  item %-8s -> colour method, then icon 0x%08X at the right edge : %s' % ('enabled' if enabled else 'disabled', seq[-1][2] if seq else 0, 'ok' if good else 'FAIL %s' % seq))
    return ok


def main():
    args = sys.argv[1:]
    ram = None
    if '--ram' in args:
        i = args.index('--ram'); ram = open(args[i + 1], 'rb').read(); del args[i:i + 2]
    img = open(args[0], 'rb').read()
    target = bl_target(img, HOOK_SITE)
    area = img[RH_LEAVE_EDIT - FLASH:RH_LEAVE_EDIT - FLASH + PAYLOAD_LEN]
    print(args[0].replace('\\', '/').split('/')[-1])
    if target == ADD_ITEM:
        erased = area == b'\xff' * PAYLOAD_LEN
        print('  call at 0x%08X goes to 0x%08X (scrollbar_add_item): NOT PATCHED ; payload area 0x%08X..0x%08X %s' % (
            HOOK_SITE, target, RH_LEAVE_EDIT, RH_LEAVE_EDIT + PAYLOAD_LEN - 1, 'erased' if erased else 'NOT erased'))
        print('RESULT: image without the patch (nothing to run)')
        return 0 if erased else 1
    if target == OLD_MENU_HOOK:
        print('  call at 0x%08X goes to 0x%08X: the build of this patch WITHOUT the "Complete" window (use the test of that version)' % (HOOK_SITE, target))
        print('RESULT: older build of the patch (nothing to run)')
        return 1
    assert target == RH_MENU_HOOK, 'unexpected target 0x%08X' % target
    print('  call at 0x%08X goes to 0x%08X (rh_menu_hook): PATCHED' % (HOOK_SITE, target))
    ok = True
    if ram: ok &= part_a(img, ram)
    else: print('Part A skipped (no --ram snapshot given)')
    if ram: ok &= part_d(img, ram)
    else: print('Part D skipped (no --ram snapshot given)')
    ok &= part_b(img)
    ok &= part_c(img)
    print('RESULT: %s' % ('ALL OK' if ok else 'FAILURES'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
