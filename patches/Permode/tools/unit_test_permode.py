# -*- coding: utf-8 -*-
"""Unit test of the Permode hooks in Unicorn.

    python unit_test_permode.py <image.bin> [<image.bin> ...]        (patched or not: detected from the image)

1. Style reads.  Runs the REAL bl found at each of the four style reads of the page builder (0x08062C64,
   0x08062ED4, 0x0806317E, 0x08063318) with a stub for variable_get_by_id that returns the chosen mode.
   Expected in a patched image: 7 for every mode (round, bar and data pages always built) and the mode is not
   read.  Expected in an image with the per-boot hook: 1 for modes 0, 1, 2, 11 and 6 for the others.
2. Page read (patched images).  Runs the REAL instructions 0x0806E2F2..0x0806E2F9 of the menu controller update
   (load of the page-variable id and the hooked bl) with r4 pointing at a fake controller that holds three fake
   therapy pages (ids 8, 9, 10) and with the list of therapy pages (head / tail at 0x6800BB60) in a chosen
   initial state.  Stubs: variable_get_by_id, variable_set_by_id and, in images with Learn Targets, the previous
   target of the bl (lt_page_var_hook), which returns the chosen page.
   For every mode 0..11, every page in (0, 5, 8, 9, 10, 15) and three initial list states it checks:
     - the list after the call: {round} for modes 0, 1, 2, 11; {bar, data} for the others (head, tail, prev, next);
     - the page returned: unchanged, unless it is a therapy page that does not belong to the mode's layout, in
       which case it is the first page of the layout and the page / item variables are set to (that id, 0);
     - nothing else of the fake pages is written; r4-r11 and sp are preserved.
   Degraded cases: no round page or no bar page -> page unchanged, list untouched; no data page -> list {bar}.
Prints one line per group; exit code 0 only if every case passes.  Needs the unicorn Python package."""
import os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
BASE = 0x08000000
TSS_SITES = [0x08062C64, 0x08062ED4, 0x0806317E, 0x08063318]
PAGE_SITE = 0x0806E2F6
GETVAR, SETVAR, LT_HOOK, OLD_READ = 0x08066FC6, 0x08066E7E, 0x08057C14, 0x08066F9E
RING = 0x6800BB60
SP, RET, CTL, P_ROUND, P_BAR, P_DATA = 0x2001F000, 0x08000100, 0x20001000, 0x20002000, 0x20002100, 0x20002200
CALLEE = [UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11]
SCRATCH = (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12)
ROUND_MODES = (0, 1, 2, 11)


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


def style_read(d, site, mode):
    uc = machine(d); st = {'reads': []}
    def code(u, addr, size, _):
        if addr == GETVAR: st['reads'].append(u.reg_read(UC_ARM_REG_R0)); ret(u, mode)
        elif addr == OLD_READ: st['reads'].append(-1); ret(u, 0x55)
    uc.hook_add(UC_HOOK_CODE, code)
    uc.reg_write(UC_ARM_REG_R0, 0x0C)
    uc.emu_start(site | 1, site + 4, count=200)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == site + 4
    clean = uc.reg_read(UC_ARM_REG_SP) == SP and all(uc.reg_read(r) == 0xC0DE0000 + i for i, r in enumerate(CALLEE))
    return uc.reg_read(UC_ARM_REG_R0), st['reads'], clean


LISTS = {  # name -> (head, tail, {page: (prev, next)})
 'factory order': (P_ROUND, P_DATA, {P_ROUND: (P_ROUND, P_BAR), P_BAR: (P_ROUND, P_DATA), P_DATA: (P_BAR, P_DATA)}),
 'round only': (P_ROUND, P_ROUND, {P_ROUND: (P_ROUND, P_ROUND), P_BAR: (P_BAR, P_DATA), P_DATA: (P_BAR, P_DATA)}),
 'bar + data': (P_BAR, P_DATA, {P_ROUND: (P_ROUND, P_ROUND), P_BAR: (P_BAR, P_DATA), P_DATA: (P_BAR, P_DATA)}),
}


def page_read(d, mode, page, lst, have=(1, 1, 1)):
    uc = machine(d); st = {'reads': [], 'sets': [], 'chain': 0}
    head, tail, links = LISTS[lst]
    uc.mem_write(CTL, b'\xA5' * 0x100)
    for slot, p, on in ((0x5C, P_ROUND, have[0]), (0x60, P_BAR, have[1]), (0x64, P_DATA, have[2])):
        uc.mem_write(CTL + slot, struct.pack('<I', p if on else 0))
    for p, pid in ((P_ROUND, 8), (P_BAR, 9), (P_DATA, 10)):
        uc.mem_write(p, b'\x5A' * 0x34); uc.mem_write(p + 0x20, bytes([pid])); uc.mem_write(p + 0x2C, struct.pack('<II', *links[p]))
    uc.mem_write(RING, struct.pack('<II', head, tail))
    uc.reg_write(UC_ARM_REG_R4, CTL)
    def code(u, addr, size, _):
        if addr == LT_HOOK and chain == LT_HOOK: st['chain'] += 1; st['reads'].append(u.reg_read(UC_ARM_REG_R0)); ret(u, page)
        elif addr == GETVAR:
            v = u.reg_read(UC_ARM_REG_R0); st['reads'].append(v); ret(u, {0x1BC: page, 0x20D: mode}.get(v, 0x77))
        elif addr == SETVAR: st['sets'].append((u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))); ret(u)
    uc.hook_add(UC_HOOK_CODE, code)
    uc.emu_start((PAGE_SITE - 4) | 1, PAGE_SITE + 4, count=500)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == PAGE_SITE + 4, 'did not return: pc=%08X' % uc.reg_read(UC_ARM_REG_PC)
    ring = struct.unpack('<II', uc.mem_read(RING, 8))
    lk = {p: struct.unpack('<II', uc.mem_read(p + 0x2C, 8)) for p in (P_ROUND, P_BAR, P_DATA)}
    other = all(bytes(uc.mem_read(p, 0x20)) == b'\x5A' * 0x20 and bytes(uc.mem_read(p + 0x21, 0x0B)) == b'\x5A' * 0x0B for p in (P_ROUND, P_BAR, P_DATA))
    ctl_ok = bytes(uc.mem_read(CTL, 0x5C)) == b'\xA5' * 0x5C
    clean = uc.reg_read(UC_ARM_REG_SP) == SP and uc.reg_read(UC_ARM_REG_R4) == CTL and all(uc.reg_read(r) == 0xC0DE0000 + i for i, r in enumerate(CALLEE) if i)
    return uc.reg_read(UC_ARM_REG_R0), ring, lk, st, other and ctl_ok and clean


if len(sys.argv) < 2:
    raise SystemExit('usage: unit_test_permode.py <image.bin> [<image.bin> ...]')
ok = True
def line(good, text):
    global ok
    ok &= bool(good); print('  %-4s %s' % ('PASS' if good else 'FAIL', text))
for p in sys.argv[1:]:
    d = open(p, 'rb').read(); nm = os.path.basename(p)
    tg = {bl_target(d, s) for s in TSS_SITES}
    chain_site = bl_target(d, PAGE_SITE)
    patched = chain_site not in (GETVAR, LT_HOOK)
    print('%s\n  %s' % (nm[:150], 'patched image (on the fly)' if patched else 'image without the on-the-fly patch'))
    line(len(tg) == 1 and None not in tg, 'the 4 style reads go to: %s' % ', '.join('0x%08X' % t if t else '?' for t in sorted(tg, key=lambda x: x or 0)))
    res = {m: [style_read(d, s, m) for s in TSS_SITES] for m in range(12)}
    if patched:
        good = all(r[0] == 7 and r[1] == [] and r[2] for m in res for r in res[m])
        line(good, 'style reads, 12 modes x 4 sites: always 7, mode not read')
    elif tg == {OLD_READ}:
        line(all(r[0] == 0x55 for m in res for r in res[m]), 'style reads: factory read of the global style (no per-mode hook)')
    else:
        good = all(r[0] == (1 if m in ROUND_MODES else 6) and r[1] == [0x20D] and r[2] for m in res for r in res[m])
        line(good, 'style reads, 12 modes x 4 sites (per-boot hook): 1 for modes 0, 1, 2, 11 and 6 for the others, from variable 0x020D')
    if not patched: continue
    # the previous target of the page read is the bl inside the hook
    hook = chain_site
    chain = bl_target(d, hook + 2)
    line(chain in (GETVAR, LT_HOOK), 'page read 0x%08X -> hook 0x%08X, which first calls 0x%08X (%s)' % (PAGE_SITE, hook, chain or 0, 'variable_get_by_id' if chain == GETVAR else 'lt_page_var_hook'))
    n = bad = 0
    for mode in range(12):
        rnd = mode in ROUND_MODES
        first, last = (P_ROUND, P_ROUND) if rnd else (P_BAR, P_DATA)
        allowed = (8,) if rnd else (9, 10)
        for page in (0, 5, 8, 9, 10, 15):
            for lst in LISTS:
                r0, ring, lk, st, clean = page_read(d, mode, page, lst)
                exp_page = page if (page not in (8, 9, 10) or page in allowed) else (8 if rnd else 9)
                exp_sets = [] if exp_page == page else [(0x1BC, exp_page), (0x1BD, 0)]
                good = (r0 == exp_page and st['sets'] == exp_sets and ring == (first, last) and lk[first][0] == first and lk[first][1] == last
                        and lk[last][0] == first and lk[last][1] == last and clean and st['reads'] == [0x1BC, 0x20D])
                n += 1
                if not good:
                    bad += 1; print('    FAIL mode %d page %d list %s: page %d sets %s ring %s reads %s clean %s' % (mode, page, lst, r0, st['sets'], ['%08X' % x for x in ring], st['reads'], clean))
    line(bad == 0, 'page read: %d cases (12 modes x 6 pages x 3 initial lists), %d wrong' % (n, bad))
    r0, ring, lk, st, clean = page_read(d, 7, 8, 'factory order', have=(0, 1, 1))
    line(r0 == 8 and ring == LISTS['factory order'][:2] and st['sets'] == [] and st['reads'] == [0x1BC] and clean, 'no round page: page unchanged (%d), list untouched, mode not read' % r0)
    r0, ring, lk, st, clean = page_read(d, 0, 9, 'factory order', have=(1, 0, 1))
    line(r0 == 9 and ring == LISTS['factory order'][:2] and st['sets'] == [] and st['reads'] == [0x1BC] and clean, 'no bar page: page unchanged (%d), list untouched, mode not read' % r0)
    r0, ring, lk, st, clean = page_read(d, 7, 8, 'factory order', have=(1, 1, 0))
    line(r0 == 9 and ring == (P_BAR, P_BAR) and lk[P_BAR] == (P_BAR, P_BAR) and st['sets'] == [(0x1BC, 9), (0x1BD, 0)] and clean, 'no data page, bilevel mode: list {bar}, page 8 -> %d' % r0)
print('RESULT: %s' % ('ALL PASSED' if ok else 'FAILED'))
sys.exit(0 if ok else 1)
