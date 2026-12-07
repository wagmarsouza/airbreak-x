# -*- coding: utf-8 -*-
"""Test of the Ramp Auto patch in Unicorn, running the firmware's own ramp code together with the injected code.

    python unit_test_rampauto.py <image.bin> [<image.bin> ...]        (patched or not: detected from the image)

The therapy loop is replayed pass by pass (one pass = 2 clock units = 20 ms): the therapy clock and the patient
flow are written to the therapy variables, then the REAL routines of the image are called in turn, each only
while its module is active, as the firmware does: ramp timer tick (0x080A2544), sleep-onset detector tick
(0x080BA604, which in a patched image calls the injected hook), and the ramp of the mode - the generic ramp
(0x080BB734) for modes 1..8 or the ASV ramp (0x080A1940) for mode 9. The modules are entered with their REAL
enter routines. Nothing is stubbed. The breathing is synthetic: a sine flow of +/-30 L/min.

Scenarios (Ramp Time = Auto unless said otherwise):
  S / ST / PAC (mode 4) and iVAPS (mode 6), generic ramp, start pressure 4, target 10 cmH2O:
     regular breathing (period 4 s)       -> patched: waits at 4.0, sleep onset after 30 stable breaths, then
                                             ramps to 10 at 1 cmH2O per minute; unpatched: no onset, the ramp
                                             only starts when the 30-minute window forces it
     irregular breathing                  -> no onset in either image
     regular, then a 20 s pause, regular  -> the count starts again after the pause
     no breathing                         -> the 30-minute window starts the ramp in both images
  AutoSet (mode 2)                        -> the flow criterion is not used: no onset from flow, in either image
  ASV (mode 9), start EPAP 4, EPAP 8:
     regular breathing                    -> patched: EPAP level rises to 4.0, waits there, sleep onset, then
                                             ramps to 8 at 1 cmH2O per minute and closes the ramp;
                                             unpatched: no ramp (the level goes straight to 8)
     no breathing                         -> patched: waits, then the window starts the ramp so that it ends
                                             with the window
     Ramp Time = 10 min                   -> identical level trace in the patched and the unpatched image
  Settings handler (the real code at 0x080EB89E..0x080EB8DA): Ramp Time (-1 in both) and the timed ramp time
     (0 unpatched, 180000 patched).
Prints one line per scenario; exit code 0 only if every expectation holds.  Needs the unicorn Python package."""
import math, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UcError
from unicorn.arm_const import *
BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET = 0x2001F000, 0x08000100
TIMER, ASV_RAMP, GEN_RAMP, DETECTOR = 0x20017774, 0x200179EC, 0x20004000, 0x20005000
F_TIMER_ENTER, F_TIMER_TICK = 0x080A2454, 0x080A2544
F_DET_ENTER, F_DET_TICK = 0x080BA3E4, 0x080BA604
F_GEN_ENTER, F_GEN_TICK = 0x080BB5D0, 0x080BB734
F_ASV_ENTER, F_ASV_TICK = 0x080A17C0, 0x080A1940
ONSET_SITE, SET_SITE = 0x080BA60A, 0x080EB89E
WINDOW = 180000


def bl_target(d, addr):
    h, l = struct.unpack('<HH', d[addr - BASE:addr - BASE + 4])
    if (h & 0xF800) != 0xF000 or (l & 0xD000) != 0xD000: return None
    s = (h >> 10) & 1; j1 = (l >> 13) & 1; j2 = (l >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h & 0x3FF) << 12) | ((l & 0x7FF) << 1)
    if s: imm -= 1 << 25
    return addr + 4 + imm


class Sim:
    def __init__(self, d):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, d)
        uc.mem_map(0x20000000, 0x20000); uc.mem_map(0x68000000, 0x40000)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)

    def call(self, fn, r0):
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, r0)
        uc.emu_start(fn | 1, RET, count=400000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine 0x%08X did not return' % fn
        return uc.reg_read(UC_ARM_REG_R0)

    def iv(self, n): return struct.unpack('<i', self.uc.mem_read(IV + 4 * n, 4))[0]
    def fv(self, n): return struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0]
    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<i', v))
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', v))
    def u8(self, a): return self.uc.mem_read(a, 1)[0]
    def i32(self, a): return struct.unpack('<i', self.uc.mem_read(a, 4))[0]


def breathing(kind):
    """flow (L/min) as a function of the pass number (one pass = 20 ms)."""
    if kind == 'none': return lambda n: 0.0
    if kind == 'regular': return lambda n: 30.0 * math.sin(2 * math.pi * n / 200.0)
    if kind == 'irregular':
        per = [140, 260, 180, 300, 150, 230, 120, 280, 200, 320]; amp = [30, 18, 40, 22, 35, 15, 45, 25, 12, 38]
        tot = sum(per)
        def f(n):
            x = n % tot
            for p, a in zip(per, amp):
                if x < p: return a * math.sin(2 * math.pi * x / p)
                x -= p
        return f
    if kind == 'pause':                          # 20 regular breaths, 20 s of nothing, then regular
        def f(n):
            if n < 4000: return 30.0 * math.sin(2 * math.pi * n / 200.0)
            if n < 5000: return 0.0
            return 30.0 * math.sin(2 * math.pi * (n - 5000) / 200.0)
        return f


def session(d, mode, ramp_time, timed, flow, passes, start=4.0, target=10.0):
    """One therapy session. Returns the trace: list of (pass, level, state, ramping, onset) at changes, and marks."""
    s = Sim(d)
    for n, v in ((0x12, mode), (0x6F, mode), (3, ramp_time), (0x0F, timed), (0x10, 6000)): s.siv(n, v)
    if mode == 9:
        s.sfv(0x12, start); s.sfv(0x11, target); s.sfv(0x10, 15.0)
        ramp, f_enter, f_tick, level, state = ASV_RAMP, F_ASV_ENTER, F_ASV_TICK, 0x57, 0x3E
    else:
        s.sfv(5, start); s.sfv(0x28, target)
        ramp, f_enter, f_tick, level, state = GEN_RAMP, F_GEN_ENTER, F_GEN_TICK, 0x2D, 0x1B
    s.call(F_TIMER_ENTER, TIMER); s.call(F_DET_ENTER, DETECTOR); s.call(f_enter, ramp)
    marks = {}
    lv0 = None
    for n in range(passes):
        s.siv(0, 1000 + 2 * n); s.sfv(0x25, flow(n))
        if s.u8(TIMER + 8): s.call(F_TIMER_TICK, TIMER)
        if s.u8(DETECTOR + 8): s.call(F_DET_TICK, DETECTOR)
        if s.u8(ramp + 8): s.call(f_tick, ramp)
        lv = s.fv(level)
        if 'at_start' not in marks and abs(lv - start) < 0.011: marks['at_start'] = n
        if 'onset' not in marks and s.iv(0x78) == 1: marks['onset'] = n
        if 'leaves_start' not in marks and 'at_start' in marks and lv > start + 0.05: marks['leaves_start'] = n; marks['stable_at_leave'] = s.iv(0x79)
        if 'at_target' not in marks and abs(lv - target) < 0.005: marks['at_target'] = n
        if 'ramp_closed' not in marks and 'at_start' in marks and s.iv(0x76) == 0: marks['ramp_closed'] = n
        if n % 500 == 0: marks.setdefault('trace', []).append(round(lv, 3))
    marks['final_level'] = s.fv(level); marks['final_state'] = s.iv(state); marks['stable'] = s.iv(0x79); marks['ramp_end_flag'] = s.iv(0x0B)
    marks['max_wait_level'] = None
    return marks


def settings(d):
    s = Sim(d)
    obj, p3, pf = 0x20006000, IV + 4 * 3, IV + 4 * 0x0F
    s.uc.mem_write(obj + 8, struct.pack('<II', p3, pf))
    s.siv(3, 123); s.siv(0x0F, 456)
    uc = s.uc
    uc.reg_write(UC_ARM_REG_SP, SP - 16); uc.mem_write(SP - 16, struct.pack('<4I', 0, 0, 0, RET | 1))   # pop {r0, r4, r5, pc}
    uc.reg_write(UC_ARM_REG_R0, p3); uc.reg_write(UC_ARM_REG_R4, obj)
    uc.emu_start(SET_SITE | 1, RET, count=200)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET
    return s.iv(3), s.iv(0x0F)


if len(sys.argv) < 2:
    raise SystemExit('usage: unit_test_rampauto.py <image.bin> [<image.bin> ...]')
ok = True
def line(good, text):
    global ok
    ok &= bool(good); print('  %-4s %s' % ('PASS' if good else 'FAIL', text))
def rate(m):
    """cmH2O per minute between leaving the start level and reaching the target (3000 passes = 1 minute)."""
    if 'leaves_start' not in m or 'at_target' not in m: return None
    return (m['_target'] - m['_start']) / ((m['at_target'] - m['leaves_start']) / 3000.0)
for p in sys.argv[1:]:
    d = open(p, 'rb').read(); nm = os.path.basename(p)
    patched = bl_target(d, ONSET_SITE) != 0x080BA654
    print('%s\n  %s' % (nm[:150], 'patched image' if patched else 'unpatched image'))
    r3, rf = settings(d)
    line(r3 == -1 and rf == (WINDOW if patched else 0), 'settings handler, Ramp Time = Auto: Ramp Time %d, timed ramp time %d (expected %d)' % (r3, rf, WINDOW if patched else 0))
    for mode, name in ((4, 'S / ST / PAC (mode 4)'), (6, 'iVAPS (mode 6)')):
        m = session(d, mode, -1, WINDOW if patched else 0, breathing('regular'), 30000); m['_start'], m['_target'] = 4.0, 10.0
        if patched:
            r = rate(m)
            good = 'onset' in m and 6200 <= m['onset'] <= 6900 and m.get('leaves_start', 0) >= m['onset'] and r is not None and 0.95 <= r <= 1.05 and abs(m['final_level'] - 10.0) < 0.01 and 'ramp_closed' in m
            line(good, '%s, regular breathing: at 4.0 after %.1f s, onset at %.1f s (%d stable breaths), then %.2f cmH2O/min, at 10.0 after %.1f s, ramp flag cleared: %s'
                 % (name, m.get('at_start', -1) / 50.0, m.get('onset', -1) / 50.0, m.get('stable_at_leave', -1), r or 0, m.get('at_target', -1) / 50.0, 'ramp_closed' in m))
        else:
            line('onset' not in m and abs(m['final_level'] - 4.0) < 0.02, '%s, regular breathing: no onset in 10 min, level still %.2f (waiting)' % (name, m['final_level']))
        m = session(d, mode, -1, WINDOW if patched else 0, breathing('irregular'), 30000)
        line('onset' not in m and abs(m['final_level'] - 4.0) < 0.02, '%s, irregular breathing: no onset in 10 min, level %.2f, stable count %d' % (name, m['final_level'], m['stable']))
    m = session(d, 4, -1, WINDOW if patched else 0, breathing('pause'), 14000)
    if patched:
        line('onset' in m and 11200 <= m['onset'] <= 11900, 'mode 4, 20 regular breaths, 20 s pause, regular again: onset at %.1f s (30 stable breaths counted from the end of the pause at 100 s)' % (m.get('onset', -1) / 50.0))
    else:
        line('onset' not in m, 'mode 4, pause scenario: no onset')
    m = session(d, 4, -1, WINDOW if patched else 0, breathing('none'), 93000); m['_start'], m['_target'] = 4.0, 10.0
    r = rate(m)
    good = 'onset' not in m and m.get('leaves_start') is not None and abs(m['leaves_start'] - (90000 - 18000)) < 400 and r is not None and 0.95 <= r <= 1.05 and abs(m['final_level'] - 10.0) < 0.01
    line(good, 'mode 4, no breathing: no onset; the window starts the ramp at %.1f min, %.2f cmH2O/min, at 10.0 at %.1f min' % (m.get('leaves_start', -1) / 3000.0, r or 0, m.get('at_target', -1) / 3000.0))
    m = session(d, 2, -1, WINDOW if patched else 0, breathing('regular'), 12000)
    line('onset' not in m and m['stable'] == 0, 'AutoSet (mode 2), regular flow, no breath events: flow criterion not used (no onset, stable count %d)' % m['stable'])
    # ASV
    m = session(d, 9, -1, WINDOW if patched else 0, breathing('regular'), 30000, 4.0, 8.0); m['_start'], m['_target'] = 4.0, 8.0
    if patched:
        r = rate(m)
        good = ('onset' in m and 6200 <= m['onset'] <= 6900 and m.get('leaves_start', 0) >= m['onset'] and r is not None and 0.95 <= r <= 1.05
                and abs(m['final_level'] - 8.0) < 0.01 and m['ramp_end_flag'] == 1 and 'ramp_closed' in m)
        line(good, 'ASV (mode 9), regular breathing: EPAP level at 4.0 after %.1f s, started at %.1f s, then %.2f cmH2O/min, at 8.0 after %.1f s, ramp closed: %s'
             % (m.get('at_start', -1) / 50.0, m.get('onset', -1) / 50.0, r or 0, m.get('at_target', -1) / 50.0, 'ramp_closed' in m))
    else:
        line(m.get('at_target', 99999) < 1500 and abs(m['final_level'] - 8.0) < 0.01, 'ASV (mode 9), Auto: no ramp, EPAP level at 8.0 after %.1f s' % (m.get('at_target', -1) / 50.0))
    if patched:
        m = session(d, 9, -1, WINDOW, breathing('none'), 93000, 4.0, 8.0); m['_start'], m['_target'] = 4.0, 8.0
        r = rate(m)
        good = m.get('leaves_start') is not None and abs(m['leaves_start'] - (90000 - 12000)) < 400 and r is not None and 0.95 <= r <= 1.05 and abs(m['final_level'] - 8.0) < 0.01 and m['stable'] == 0
        line(good, 'ASV (mode 9), no breathing: waits at 4.0; the window starts the ramp at %.1f min, %.2f cmH2O/min, at 8.0 at %.1f min' % (m.get('leaves_start', -1) / 3000.0, r or 0, m.get('at_target', -1) / 3000.0))
    m = session(d, 9, 60000, 60000, breathing('regular'), 32000, 4.0, 8.0)
    line(abs(m['final_level'] - 8.0) < 0.01 and 29000 <= m.get('at_target', 0) <= 30100 and 'onset' not in m, 'ASV (mode 9), Ramp Time 10 min: timed ramp, at 8.0 after %.2f min; trace %s' % (m.get('at_target', -1) / 3000.0, m['trace'][::12]))
    globals().setdefault('TIMED', {})[patched] = m['trace']
if len(globals().get('TIMED', {})) == 2:
    line(TIMED[True] == TIMED[False], 'ASV timed ramp: level trace identical in the patched and the unpatched image (%d samples)' % len(TIMED[True]))
print('RESULT: %s' % ('ALL PASSED' if ok else 'FAILED'))
sys.exit(0 if ok else 1)
