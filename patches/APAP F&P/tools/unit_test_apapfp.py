#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit test of the Mode APAP F&P patch, run in Unicorn with the instructions of the image.

    python unit_test_apapfp.py <image> [<symbol file of the payload> [<the input image, for the KPAP comparison>]]

The four injected therapy routines (the pointers at 0x080F8B18, 0x080F92B0, 0x080F8D58 and 0x080F88B4) are executed from the
image once per pass of 100 ms, in that order, and compared on EVERY pass with the reference model fp_model.py: the level above
the minimum (float variable 0xA2), the eight state words, the floor the factory sum routine is given, and the floor left
afterwards. Whatever an earlier package put at those pointers runs too. Stand-ins, for what needs the running machine:
  variable_get_by_id / variable_set_by_id   a table set by the test (Mode, the APAP F&P flag, SensAwake, the two event counters)
  factory flattening step 0x080B7230        raises its component by 0.3 when the test says the breath is flow limited; counted
  factory snore step 0x080B2F88 / apnea step 0x080B96F4   write marker values (0.7 / 0.9) into their components
  factory sum step 0x080B9C54               records the floor it is given and writes floor + components, kept below Max Pressure
  the patient                               a flow wave built by the test (period, volume, irregular stretches)
Scenarios:
  control    flag clear, or Mode not AutoSet: only what was there before runs; the state words are not touched
  rules      each rule on its own, with the numbers it must produce (R1 .. R9 of the model)
  night      40 minutes of breathing with random events and irregular stretches, SensAwake On
  kpap       (images with the KairosPAP package) the routine at the pointer 0x080F93D0, every pass of 10 ms, with a stand-in for
             the factory final command 0x080BC992: KPAP acts in APAP F&P as in AutoSet; in Mode APAP and Mode AutoSet for Her
             the relief is, bit for bit, the one KairosPAP gives in Mode AutoSet for the same breathing; nothing in other modes
  menu       the two routines of the Mode page (load and store of the option set), with stand-ins for the factory load
             (0x0806A4E6) and store (0x0806AE3A): APAP F&P is shown as the new option and stored as Mode = AutoSet + flag
Exit code 0 only if every expectation holds."""
import math, os, random, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import fp_model as M

F = np.float32
BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET, MODULE = 0x2001F000, 0x08000100, 0x20017000
SLOT_FLAT, SLOT_SNORE, SLOT_APNEA, SLOT_SUM = 0x080F8B18, 0x080F92B0, 0x080F8D58, 0x080F88B4
FAB_FLAT, FAB_SNORE, FAB_APNEA, FAB_SUM = 0x080B7230, 0x080B2F88, 0x080B96F4, 0x080B9C54
VAR_GET, VAR_SET = 0x08066FC6, 0x08066E7E
SLOT_FINAL, FAB_FINAL, V_KPAP = 0x080F93D0, 0x080BC992, 0x23D
OPT_LOAD, OPT_COMMIT = 0x0806A4E6, 0x0806AE3A
MOP, V_FP, V_SA, V_OA, V_HYP, V_PCV = 0x20D, 0x98, 0x99, 0x121, 0x117, 0x1F5
MODE_DESC = 0x08008584
STATE_F = (0xAF, 0xB0, 0xB1, 0xB3, 0xB4, 0xB5); STATE_I = (0x64, 0x66)
GARBAGE = 0x5A5A0000

img = open(sys.argv[1], 'rb').read()
PATCHED = struct.unpack_from('<I', img, SLOT_SUM - BASE)[0] & ~1 != FAB_SUM
N_MODES = img[MODE_DESC + 9 - BASE]; MODE_FP = N_MODES - 1
results = []


def check(name, cond, detail=''):
    results.append(bool(cond)); print('%-4s %s%s' % ('ok' if cond else 'FAIL', name, ('  [' + detail + ']') if detail else ''))


class Sim:
    def __init__(self, mode=1, flag=1, sa=1, pmin=7.0, pmax=13.0, pstart=4.0, ramp=0, hold=0, image=None):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        image = image or img
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, image)
        self.final = struct.unpack_from('<I', image, SLOT_FINAL - BASE)[0] & ~1
        uc.mem_map(0x20000000, 0x20000)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.entry = [struct.unpack_from('<I', img, s - BASE)[0] & ~1 for s in (SLOT_FLAT, SLOT_SNORE, SLOT_APNEA, SLOT_SUM)]
        self.vars = {MOP: mode, V_FP: flag, V_SA: sa, V_OA: 0, V_HYP: 0}; self.sets = []
        self.fl = 0; self.calls = [0, 0, 0, 0]; self.floor_seen = None; self.stored = None; self.commits = []
        for a, fn in ((VAR_GET, self._get), (VAR_SET, self._set), (FAB_FLAT, self._flat), (FAB_SNORE, self._snore), (FAB_APNEA, self._apnea),
                      (FAB_SUM, self._sum), (OPT_LOAD, self._load), (OPT_COMMIT, self._commit), (FAB_FINAL, self._final)):
            uc.hook_add(UC_HOOK_CODE, fn, begin=a, end=a)
        for n, v in ((0x0A, pmin), (0x09, pmax), (0x05, pstart), (0xC9, pmin)): self.sfv(n, v)
        self.siv(0x03, 6000 if ramp else 0); self.siv(0x76, hold); self.siv(0, 100000); self.siv(0x6F, 2); self.sfv(0x0D, 30.0)
        for n in STATE_F + (0xAE,): self.sfw(n, GARBAGE | n)
        for n in STATE_I: self.siv(n, GARBAGE | n)

    def _ret(self, uc): uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
    def _get(self, uc, addr, size, _):
        uc.reg_write(UC_ARM_REG_R0, self.vars.get(uc.reg_read(UC_ARM_REG_R0) & 0xFFFF, 0) & 0xFFFFFFFF); self._ret(uc)
    def _set(self, uc, addr, size, _):
        k, v = uc.reg_read(UC_ARM_REG_R0) & 0xFFFF, uc.reg_read(UC_ARM_REG_R1)
        self.vars[k] = v; self.sets.append((k, v)); self._ret(uc)
    def _flat(self, uc, addr, size, _):
        self.calls[0] += 1
        if self.fl: self.sfv(0xA2, self.fv(0xA2) + F(0.3))
        self._ret(uc)
    def _snore(self, uc, addr, size, _): self.calls[1] += 1; self.sfv(0xD5, 0.7); self._ret(uc)
    def _apnea(self, uc, addr, size, _): self.calls[2] += 1; self.sfv(0x2B, 0.9); self._ret(uc)
    def _sum(self, uc, addr, size, _):
        self.calls[3] += 1
        fl = self.fv(0xC9); self.floor_seen = fl
        self.sfv(0x28, min(F(fl + self.fv(0xA2) + self.fv(0xD5) + self.fv(0x2B)), self.fv(0x09))); self._ret(uc)
    def _final(self, uc, addr, size, _):                              # factory: command = min(pressure + relief term, ceiling) + offset
        self.sfv(0x2A, F(min(F(self.fv(0x2D) + self.fv(0x29)), self.fv(0x0D)) + self.fv(0x34))); self._ret(uc)
    def _load(self, uc, addr, size, _):                               # factory: option shown <- stored value
        acc = uc.reg_read(UC_ARM_REG_R0); uc.mem_write(acc + 0x15, bytes([self.vars[MOP] & 0xFF])); self._ret(uc)
    def _commit(self, uc, addr, size, _):                             # factory: stored value <- option shown
        acc = uc.reg_read(UC_ARM_REG_R0); cur = uc.mem_read(acc + 0x15, 1)[0]
        self.commits.append(cur); self.vars[MOP] = cur; uc.reg_write(UC_ARM_REG_R0, 1); self._ret(uc)

    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<I', v & 0xFFFFFFFF))
    def iv(self, n): return struct.unpack('<I', self.uc.mem_read(IV + 4 * n, 4))[0]
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', float(v)))
    def fv(self, n): return F(struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0])
    def sfw(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<I', v))
    def fw(self, n): return struct.unpack('<I', self.uc.mem_read(FV + 4 * n, 4))[0]
    def state(self):
        return tuple(self.fw(n) for n in STATE_F) + (self.iv(0x64), self.fw(0xAE)), F(struct.unpack('<f', struct.pack('<I', self.iv(0x66)))[0])

    def call(self, fn, r0=MODULE, count=400000):
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, r0)
        uc.emu_start(fn | 1, RET, count=count)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine %08X did not return' % fn
        return uc.reg_read(UC_ARM_REG_R0)

    def tick(self, flow, fl=0):
        """one pass of 100 ms: the four module steps, as the therapy loop calls them"""
        self.siv(0, self.iv(0) + 10); self.sfv(0x25, flow); self.fl = fl
        self.sfv(0xD5, 0.0); self.sfv(0x2B, 0.0)
        for e in self.entry: self.call(e)


class Patient:
    """flow wave: half sines; period in passes, volume in ml"""
    def __init__(self, period=40, vol=450.0):
        self.period = period; self.vol = vol; self.k = 0; self.begin()

    def begin(self):
        self.ti = max(8, int(self.period * 0.4)); self.te = self.period - self.ti
        self.peak = self.vol / (self.ti * 0.1 / 60.0 * 1000.0 * 2.0 / math.pi)      # L/min: volume of a half sine

    def flow(self):
        k = self.k
        f = self.peak * math.sin(math.pi * (k + 0.5) / self.ti) if k < self.ti else -0.6 * self.peak * self.ti / self.te * math.sin(math.pi * (k - self.ti + 0.5) / self.te)
        self.k += 1
        end = self.k >= self.period
        if end: self.k = 0
        return f, end


def run(sim, model, pat, ticks, script=None, name='', quiet=False, post=None):
    """drives payload and model with the same inputs; script(tick, sim, pat, ctx) may change settings, counters and the patient.
    Returns the list of per-pass targets and the number of passes that differed."""
    bad = 0; first = None; out = []; ctx = {'fl_breath': 0, 'breath': 0}
    for k in range(ticks):
        if script: script(k, sim, pat, ctx)
        flow, end = pat.flow()
        fl = 1 if (ctx['fl_breath'] and pat.k == pat.ti + 1) else 0             # the factory flags the breath as its inspiration ends
        if fl: ctx['fl_breath'] -= 1
        if end:
            ctx['breath'] += 1
            pat.begin()
        floor0 = sim.fv(0xC9)
        sim.tick(flow, fl)
        inp = dict(now=sim.iv(0), flow=flow, fl=fl, oa=sim.vars[V_OA], hyp=sim.vars[V_HYP], hold=sim.iv(0x76), pmin=sim.fv(0x0A), pmax=sim.fv(0x09),
                   pstart=sim.fv(0x05), ramp=1 if struct.unpack('<i', struct.pack('<I', sim.iv(0x03)))[0] >= 1 else 0, sa_on=sim.vars[V_SA])
        above, offq = model.step(inp)
        words, vacc = model.words()
        fl_exp = floor0
        if offq:
            fl_exp = F(floor0 - F(F(offq) * F(1.0 / 16384.0)))
            if fl_exp < F(4.0): fl_exp = floor0 if floor0 < F(4.0) else F(4.0)
        if post: post(k, sim, flow)
        sw, sv = sim.state()
        okk = (sim.fv(0xA2) == above and sw == words and sv.tobytes() == vacc.tobytes() and sim.floor_seen == fl_exp and sim.fv(0xC9) == floor0
               and sim.fv(0xD5) == F(0.0) and sim.fv(0x2B) == F(0.0))
        if not okk:
            bad += 1
            if first is None:
                first = 'pass %d: level %.3f / %.3f ; floor %.4f / %.4f ; words %s / %s ; vacc %r / %r' % (k, sim.fv(0xA2), above, sim.floor_seen, fl_exp,
                        ' '.join('%08X' % x for x in sw), ' '.join('%08X' % x for x in words), sv, vacc)
        out.append(float(sim.fv(0x28)))
    if not quiet: check('%s: payload = model on every pass (%d passes)' % (name, ticks), bad == 0, first or '')
    return out, bad


def at(out, tick): return out[tick]


def scenario_control():
    for label, mode, flag in (('Mode AutoSet, flag clear', 1, 0), ('Mode CPAP, flag set', 0, 1), ('Mode S, flag set', 3, 1)):
        s = Sim(mode=mode, flag=flag); pat = Patient()
        before = s.state()
        for k in range(300):
            flow, end = pat.flow()
            if end: pat.begin()
            s.tick(flow, 1 if k % 40 == 17 else 0)
        check('control (%s): state words untouched, factory steps run, components kept' % label,
              s.state()[0] == before[0] and s.calls == [300] * 4 and s.fv(0xD5) == F(0.7) and s.fv(0x2B) == F(0.9) and s.floor_seen == F(7.0) and s.fv(0xA2) > F(1.0),
              'calls %s ; 0xA2 %.2f ; floor %.2f' % (s.calls, s.fv(0xA2), s.floor_seen))


def scenario_rules():
    # R8 + R7: session start with SensAwake On and no ramp: at the Start Pressure until the first event, then back at 0.12 cmH2O/s
    s = Sim(); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k == 600: ctx['fl_breath'] = 3                             # three limited breaths
    out, _ = run(s, m, pat, 1400, sc, 'start at the awake pressure, first flow limitation')
    check('  start: target 4.0 from the first pass until the event', all(abs(x - 4.0) < 1e-6 for x in out[2:600]), 'pass 300: %.3f' % out[300])
    k1 = next(k for k in range(600, 1400) if out[k] > 4.01)
    rate = (out[k1 + 100] - out[k1]) / 10.0
    check('  third limited breath at the awake pressure: back to Min Pressure (7.0) at 0.12 cmH2O/s, no step', abs(rate - 0.12) < 0.004 and abs(max(out) - 7.0) < 1e-3 and m.sa == M.ASLEEP,
          'starts at pass %d ; rate %.4f ; max %.3f' % (k1, rate, max(out)))
    # R1: 150 s later one step down
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k == 200: ctx['fl_breath'] = 3
    out2, bad = run(s, m, pat, 2000, sc, 'response and decay')
    check('  R1: 150 s without events -> -0.5 (8.0 -> 7.5), no further', bad == 0 and abs(out2[-1] - 7.5) < 1e-6 and abs(out2[600] - 8.0) < 1e-6, 'pass 600 %.3f ; end %.3f' % (out2[600], out2[-1]))
    # R2: a response on the third limited breath in a row, the next ones 10 s apart while the run lasts: +1.0 each while no decrease has
    # happened and the pressure is below 10 (never past 10), +0.5 from 10 up ; a normal breath resets the run
    for nb, exp in ((2, 7.0), (3, 8.0), (5, 8.0), (6, 9.0), (9, 10.0), (12, 10.5)):
        s = Sim(sa=0); m = M.Model(); pat = Patient()
        def sc(k, sim, pat, ctx, nb=nb):
            if k == 200: ctx['fl_breath'] = nb
        out, bad = run(s, m, pat, 800, sc, quiet=True)
        check('  R2: %d limited breaths in a row -> %.1f' % (nb, exp), bad == 0 and abs(out[-1] - exp) < 1e-6, 'end %.3f ; differing passes %d' % (out[-1], bad))
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k in (200, 200 + 3 * 40, 200 + 6 * 40): ctx['fl_breath'] = 2          # 2 limited, 1 normal, three times
    out, bad = run(s, m, pat, 900, sc, quiet=True)
    check('  R2: limited breaths in pairs separated by a normal breath -> no step', bad == 0 and abs(out[-1] - 7.0) < 1e-6, 'end %.3f' % out[-1])
    # size by the pressure history (US 7,882,834, fig. 9): after one decrease a flow limitation gives +0.5 ; a second one +0.5 ; then, the
    # increases adding up to 1.0, +1.0 ; and the one that would pass 10 stops at 10
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k in (200, 2000, 2200, 2400, 2600): ctx['fl_breath'] = 3
    out, bad = run(s, m, pat, 2900, sc, quiet=True)
    got = [round(out[k], 3) for k in (600, 1950, 2180, 2380, 2580, 2850)]
    check('  size by history: 7.0 +1.0 = 8.0 ; decay 7.5 ; +0.5 = 8.0 ; +0.5 = 8.5 ; +1.0 = 9.5 ; +0.5 = 10.0 (stops at 10)', bad == 0 and got == [8.0, 7.5, 8.0, 8.5, 9.5, 10.0],
          str(got) + ' differing %d' % bad)
    # four decreases in a row (2.0): a flow limitation gives +1.0, a hypopnea +1.5
    for label, hyp, exp in (('flow limitation +1.0', 0, 9.0), ('hypopnea +1.5', 1, 9.5)):
        s = Sim(sa=0); m = M.Model(); pat = Patient()
        def sc(k, sim, pat, ctx, hyp=hyp):
            if k in (100, 250, 400): sim.vars[V_HYP] += 1
            if k == 6600:
                if hyp: sim.vars[V_HYP] += 1
                else: ctx['fl_breath'] = 3
        out, bad = run(s, m, pat, 7000, sc, quiet=True)
        check('  size by history: 10.0, four decreases to 8.0, then %s' % label, bad == 0 and abs(out[500] - 10.0) < 1e-6 and abs(out[6550] - 8.0) < 1e-6 and abs(out[-1] - exp) < 1e-6,
              'pass 500 %.3f ; pass 6550 %.3f ; end %.3f ; differing %d' % (out[500], out[6550], out[-1], bad))
    # wait: an event within 10 s of an increase is not answered
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k in (100, 150, 260): sim.vars[V_HYP] += 1
    out, bad = run(s, m, pat, 400, sc, quiet=True)
    check('  wait: hypopneas at 10 s, 15 s and 26 s -> +1.0, nothing, +1.0', bad == 0 and [round(out[k], 3) for k in (140, 240, 300)] == [8.0, 8.0, 9.0],
          str([round(out[k], 3) for k in (140, 240, 300)]) + ' differing %d' % bad)
    # R3: hypopnea +1.0, above 10 too (the limit of 10 is for apneas only)
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k in (100, 200, 300, 400, 500): sim.vars[V_HYP] += 1
    out, bad = run(s, m, pat, 600, sc, quiet=True)
    check('  R3: five hypopneas from 7.0 -> 8, 9, 10, 11, 12 (answered above 10 too)', bad == 0 and [round(out[k], 3) for k in (150, 250, 350, 450, 550)] == [8.0, 9.0, 10.0, 11.0, 12.0],
          str([round(out[k], 3) for k in (150, 250, 350, 450, 550)]))
    # six decreases in a row count (3.0 -> a flow limitation gives +1.5) ; at the seventh the count starts again (eight -> 0.5 -> +0.5)
    for label, nh, ndec, exp in (('six decreases (10.0 -> 7.0): flow limitation +1.5', 3, 6, 8.5), ('eight decreases (11.0 -> 7.0): flow limitation +0.5', 4, 8, 7.5)):
        s = Sim(sa=0); m = M.Model(); pat = Patient(); kfl = 400 + ndec * 1500 + 200
        def sc(k, sim, pat, ctx, nh=nh, kfl=kfl):
            if k in (100, 200, 300, 400)[:nh]: sim.vars[V_HYP] += 1
            if k == kfl: ctx['fl_breath'] = 3
        out, bad = run(s, m, pat, kfl + 400, sc, quiet=True)
        check('  size by history: %s' % label, bad == 0 and abs(out[kfl - 10] - 7.0) < 1e-6 and abs(out[-1] - exp) < 1e-6, 'before %.3f ; end %.3f ; differing %d' % (out[kfl - 10], out[-1], bad))
    # a hypopnea within 30 s after a flow-limitation response is the same event: not answered ; later it is
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k == 200: ctx['fl_breath'] = 3
        if 'kr' not in ctx and sim.fv(0x28) > F(7.5): ctx['kr'] = k
        if 'kr' in ctx and k in (ctx['kr'] + 150, ctx['kr'] + 400): sim.vars[V_HYP] += 1
    out, bad = run(s, m, pat, 1000, sc, quiet=True)
    kr = next(k for k in range(1000) if out[k] > 7.5)
    check('  hypopnea 15 s after a flow-limitation response: no second response ; 40 s after: +1.0', bad == 0 and abs(out[kr + 390] - 8.0) < 1e-6 and abs(out[kr + 450] - 9.0) < 1e-6,
          'response at pass %d ; +39 s %.3f ; +45 s %.3f ; differing %d' % (kr, out[kr + 390], out[kr + 450], bad))
    # R4: single apnea no answer ; second within 150 s +1 ; after three answers 5 min pause ; window expiry
    s = Sim(sa=0, pmin=5.0, pmax=20.0, pstart=5.0); m = M.Model(); pat = Patient()
    ev = {100: 1, 2000: 1, 2600: 1, 3200: 1, 3800: 1, 4400: 1, 5000: 1, 8500: 1, 9000: 1}
    def sc(k, sim, pat, ctx):
        if k in ev: sim.vars[V_OA] += 1
    out, bad = run(s, m, pat, 9300, sc, quiet=True)
    got = [round(out[k], 3) for k in (150, 1650, 2050, 2650, 3250, 3850, 4450, 5050, 8550, 9050)]
    # 100: arms ; no second -> window ends, decay ; 2000 arms ; 2600 +1 (6) ; 3200 +1 (7) ; 3800 +1 (8) and pause 5 min ; 4400, 5000 in the pause ;
    # 8500: pause over (3800 + 3000), arms ; 9000 +1
    check('  R4: isolated apnea no answer ; apneas within 150 s +1 each ; pause of 5 min after three answers', bad == 0 and got[0] == 5.0 and got[1] == 5.0 and got[2] == 5.0
          and got[3] == 6.0 and got[4] == 7.0 and got[5] == 8.0 and got[6] == 8.0 and got[7] == 8.0 and got[9] == got[8] + 1.0, str(got) + ' differing %d' % bad)
    # R6: ceiling
    s = Sim(sa=0, pmin=7.0, pmax=8.2); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k in (100, 200, 300): sim.vars[V_HYP] += 1
    out, bad = run(s, m, pat, 400, sc, quiet=True)
    check('  R6: the level stops at Max Pressure (7.0 -> 8.0 -> 8.2)', bad == 0 and abs(out[150] - 8.0) < 1e-6 and abs(out[350] - 8.2) < 1e-5, '%.3f %.3f' % (out[150], out[350]))
    # R9: settling time
    s = Sim(sa=1, hold=1); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k == 100: sim.vars[V_HYP] += 1
        if k == 300: sim.siv(0x76, 0)
        if k == 400: sim.vars[V_HYP] += 1
    out, bad = run(s, m, pat, 900, sc, quiet=True)
    check('  R9: during the settling time events are not answered, the awake pressure holds ; afterwards the event brings the pressure back to Min Pressure', bad == 0
          and abs(out[250] - 4.0) < 1e-6 and abs(max(out) - 7.0) < 1e-3 and abs(out[-1] - 7.0) < 1e-6, 'pass 250 %.3f ; max %.3f' % (out[250], max(out)))
    # R8: ramp on -> starts asleep ; SensAwake Off -> starts asleep
    for label, kw in (('Ramp Time on', dict(ramp=1)), ('SensAwake Off', dict(sa=0)), ('Start Pressure = Min Pressure', dict(pstart=7.0))):
        s = Sim(**kw); m = M.Model(); pat = Patient()
        out, bad = run(s, m, pat, 200, None, quiet=True)
        check('  R8: %s -> the session starts at Min Pressure' % label, bad == 0 and all(abs(x - 7.0) < 1e-6 for x in out), 'pass 100 %.3f' % out[100])
    # R7: detection by irregular breathing, descent at 0.025 cmH2O/s to the Start Pressure, stay, event, return.
    # (Start Pressure 6.0: 1 cmH2O below the minimum. The awake condition compares the breaths with a baseline that follows
    # them, so it lasts about 20 breaths of steadily larger breathing; R7b then gives a longer descent up.)
    s = Sim(ramp=1, pstart=6.0); m = M.Model(); pat = Patient(); rnd = random.Random(5)
    def sc(k, sim, pat, ctx):
        if 1500 <= k and pat.k == 0:                                    # awake: large, irregular breaths, for good
            pat.period = rnd.choice((22, 30, 44, 60)); pat.vol = rnd.choice((600.0, 800.0, 1000.0)); pat.begin()
        if k == 6000: ctx['fl_breath'] = 3
    out, bad = run(s, m, pat, 7500, sc, 'SensAwake: detection, descent, stay, event, return')
    kd = next((k for k in range(1500, 7500) if out[k] < 6.999), None)
    rate = (out[kd + 10] - out[kd + 410]) / 40.0 if kd else 0
    kh = next((k for k in range(1500, 7500) if out[k] <= 6.0005), None)
    check('  R7: asleep and regular for 150 s -> no descent', all(abs(x - 7.0) < 1e-6 for x in out[:1500]))
    check('  R7: descent starts within 60 s of the irregular breathing, at 0.025 to 0.05 cmH2O/s', kd is not None and kd - 1500 < 600 and 0.024 < rate < 0.051, 'pass %s ; rate %.4f' % (kd, rate))
    check('  R7: reaches the Start Pressure (6.0) and stays there for 6 min, until the event', kh is not None and kh < 2400 and all(abs(x - 6.0) < 1e-3 for x in out[kh:6000]), 'at pass %s' % kh)
    check('  R7: the event brings the pressure back to Min Pressure (7.0) at 0.12 cmH2O/s, no step', abs(max(out[6000:]) - 7.0) < 1e-3 and abs(out[-1] - 7.0) < 1e-6, 'max %.3f' % max(out[6000:]))
    # R7b: the awake condition does not last: the descent goes on to the Start Pressure all the same and stays ; three limited breaths
    # in a row bring the pressure back (exit trigger)
    s = Sim(ramp=1); m = M.Model(); pat = Patient(); rnd = random.Random(9)
    def sc(k, sim, pat, ctx):
        if 600 <= k < 1100 and pat.k == 0:
            pat.period = rnd.choice((22, 30, 44, 60)); pat.vol = rnd.choice((600.0, 800.0, 1000.0)); pat.begin()
        elif k >= 1100 and pat.k == 0 and pat.vol != 450.0:
            pat.period = 40; pat.vol = 450.0; pat.begin()
        if k == 3600: ctx['fl_breath'] = 3
    out, bad = run(s, m, pat, 4500, sc, 'SensAwake: breathing settles during the descent')
    check('  R7b: the descent is not given up when the breathing settles: reaches 4.0, stays ; three limited breaths -> back at 7.0', abs(min(out) - 4.0) < 1e-3
          and abs(out[3590] - 4.0) < 1e-3 and abs(out[-1] - 7.0) < 1e-6 and m.sa == M.ASLEEP, 'lowest %.3f ; pass 3590 %.3f ; end %.3f' % (min(out), out[3590], out[-1]))
    # exit trigger during the descent: three limited breaths in a row -> back from where the pressure is
    s = Sim(ramp=1); m = M.Model(); pat = Patient(); rnd = random.Random(9)
    def sc(k, sim, pat, ctx):
        if 600 <= k and 'k_fl' not in ctx and pat.k == 0:
            pat.period = rnd.choice((22, 30, 44, 60)); pat.vol = rnd.choice((600.0, 800.0, 1000.0)); pat.begin()
        elif 'k_fl' in ctx and pat.k == 0 and pat.vol != 450.0:           # from the trigger on the breathing is regular again
            pat.period = 40; pat.vol = 450.0; pat.begin()
        if k == ctx.get('k_fl', -1): ctx['fl_breath'] = 3
        if 'k_fl' not in ctx and k > 700 and sim.fv(0x28) < F(6.5): ctx['k_fl'] = k + 1
    out, bad = run(s, m, pat, 3000, sc, 'SensAwake: exit trigger during the descent')
    lo = min(out); klo = out.index(lo)
    check('  exit trigger: three limited breaths during the descent -> the pressure turns back before the Start Pressure', 4.5 < lo < 6.5 and max(out[klo:klo + 400]) > lo + 0.5,
          'lowest %.3f at pass %d ; 40 s later %.3f' % (lo, klo, max(out[klo:klo + 400])))
    # SensAwake switched Off while at the awake pressure -> return
    s = Sim(); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k == 300: sim.vars[V_SA] = 0
    out, bad = run(s, m, pat, 800, sc, quiet=True)
    check('  SensAwake switched Off at the awake pressure -> back to Min Pressure at 0.12 cmH2O/s', bad == 0 and abs(out[299] - 4.0) < 1e-6 and abs(out[-1] - 7.0) < 1e-6
          and abs((out[400] - out[300]) / 10.0 - 0.12) < 0.004, 'rate %.4f' % ((out[400] - out[300]) / 10.0))
    # restart: therapy stopped for more than 0.5 s -> the state starts again
    s = Sim(sa=0); m = M.Model(); pat = Patient()
    def sc(k, sim, pat, ctx):
        if k == 100: sim.vars[V_HYP] += 1
        if k == 300: sim.siv(0, sim.iv(0) + 500)                        # 5 s without passes
    out, bad = run(s, m, pat, 400, sc, quiet=True)
    check('  a gap of 5 s in the passes: the state starts again (8.0 -> 7.0)', bad == 0 and abs(out[250] - 8.0) < 1e-6 and abs(out[-1] - 7.0) < 1e-6, '%.3f %.3f' % (out[250], out[-1]))


def scenario_night():
    rnd = random.Random(20261118)
    s = Sim(pmin=6.0, pmax=14.0, pstart=4.4, hold=1); m = M.Model(); pat = Patient(period=38, vol=420.0)
    st = {'awake': 0}
    def sc(k, sim, pat, ctx):
        if k == 150: sim.siv(0x76, 0)
        if pat.k == 0:
            if st['awake'] > 0:
                st['awake'] -= 1
                pat.period = rnd.choice((20, 26, 34, 48, 62)); pat.vol = rnd.choice((300.0, 650.0, 900.0, 1100.0))
            else:
                pat.period = 38 + rnd.randint(-2, 2); pat.vol = 420.0 + rnd.uniform(-30, 30)
                if rnd.random() < 0.02: st['awake'] = rnd.randint(4, 60)
                if rnd.random() < 0.02: ctx['fl_breath'] = rnd.randint(1, 9)
            pat.begin()
        r = rnd.random()
        if r < 0.0006: sim.vars[V_HYP] += 1
        elif r < 0.0012: sim.vars[V_OA] += 1
        elif r < 0.00125: sim.vars[V_SA] ^= 1
    out, bad = run(s, m, pat, 24000, sc, 'night (40 min, random events, irregular stretches, SensAwake toggled)')
    sa = sum(1 for t, x in m.log if x == 'sa'); steps = sum(1 for t, x in m.log if x != 'sa')
    check('  the night exercised the rules', sa >= 2 and steps >= 10 and min(out) < 5.0 and max(out) > 8.0, 'detections %d ; steps up %d ; pressure %.2f .. %.2f' % (sa, steps, min(out), max(out)))


KP_WORDS = ((0x08, 'i'), (0x41, 'i'), (0x21, 'f'))                 # state of KairosPAP: integer 0x08, 0x41, float slot 0x21
KM_WORDS = ((0x65, 'i'), (0x67, 'i'), (0x68, 'i'))                 # state of the layer in Mode APAP / AutoSet for Her


def final_run(mode, kpap, passes=4000, flag=0, image=None, base=10.0, runmode=2):
    """the routine at 0x080F93D0 on every pass of 10 ms, breathing 15 / min ; returns the commands and the six words"""
    s = Sim(mode=mode, flag=flag, image=image); s.vars[V_KPAP] = kpap; s.siv(0x6F, runmode)
    for n, t in KP_WORDS + KM_WORDS:
        if t == 'i': s.siv(n, 0x70000000 | n)
        else: s.sfw(n, 0x70000000 | n)
    out = []
    for k in range(passes):
        ph = (k % 400) / 400.0
        flow = 30.0 * math.sin(2 * math.pi * ph / 0.8) if ph < 0.4 else -18.0 * math.sin(math.pi * (ph - 0.4) / 0.6)
        s.siv(0, s.iv(0) + 1); s.sfv(0x25, flow); s.sfv(0x2D, base); s.sfv(0x29, 0.0)
        s.call(s.final)
        out.append(s.fv(0x2A).tobytes())
    words = [s.iv(n) if t == 'i' else s.fw(n) for n, t in KP_WORDS + KM_WORDS]
    return out, words, s


def scenario_kpap(ref_image):
    f32 = lambda b: float(np.frombuffer(b, dtype=np.float32)[0])
    a, wa, _ = final_run(1, 1)
    lo = min(f32(x) for x in a)
    check('kpap: Mode AutoSet, KPAP On: relief is given (command 10.0 -> lowest %.2f) with the three words of KairosPAP' % lo, 5.0 <= lo < 9.0 and wa[:3] != [0x70000008, 0x70000041, 0x70000021]
          and wa[3:] == [0x70000065, 0x70000067, 0x70000068], ' '.join('%08X' % w for w in wa))
    if ref_image:
        r, wr, _ = final_run(1, 1, image=ref_image)
        check('kpap: Mode AutoSet: the commands are, bit for bit, those of the input image (this package adds nothing there)', r == a and wr == wa)
    f, wf, _ = final_run(1, 1, flag=1)
    check('kpap: APAP F&P (Mode AutoSet + flag), KPAP On: the same relief as in AutoSet', f == a and wf == wa)
    for mode, name in ((11, 'AutoSet for Her'), (2, 'APAP')):
        b, wb, _ = final_run(mode, 1)
        check('kpap: Mode %s, KPAP On: the commands are, bit for bit, those of Mode AutoSet ; the words of KairosPAP are not touched, the other three hold the state' % name,
              b == a and wb[:3] == [0x70000008, 0x70000041, 0x70000021] and wb[3:] == wa[:3], ' '.join('%08X' % w for w in wb))
        c, wc, _ = final_run(mode, 0)
        check('kpap: Mode %s, KPAP Off: factory command on every pass, no word touched' % name, all(f32(x) == 10.0 for x in c) and wc == [0x70000008, 0x70000041, 0x70000021, 0x70000065, 0x70000067, 0x70000068])
    for mode, runmode, name in ((3, 4, 'S'), (7, 6, 'ASV'), (9, 9, 'iVAPS'), (11, 1, 'AutoSet for Her but CPAP running mode')):
        c, wc, _ = final_run(mode, 1, runmode=runmode)
        check('kpap: Mode %s, KPAP On: factory command on every pass, no word touched' % name, all(f32(x) == 10.0 for x in c) and wc == [0x70000008, 0x70000041, 0x70000021, 0x70000065, 0x70000067, 0x70000068])
    lo5, _, _ = final_run(11, 1, base=5.0)
    check('kpap: Mode AutoSet for Her at 5 cmH2O: no relief (the layer gives none at 5 and below)', all(f32(x) == 5.0 for x in lo5))
    # KPAP together with the APAP F&P engine: the engine still equals the model on every pass while KPAP gives relief
    s = Sim(pstart=7.0); s.vars[V_KPAP] = 1; m = M.Model(); pat = Patient(); got = []
    def sc(k, sim, pat, ctx):
        if k in (100, 300): sim.vars[V_HYP] += 1
    def post(k, sim, flow):
        for j in range(10):
            sim.siv(0, sim.iv(0) - 9 + j) if j == 0 else sim.siv(0, sim.iv(0) + 1)
            sim.sfv(0x2D, sim.fv(0x28)); sim.sfv(0x29, 0.0); sim.call(sim.final); got.append(float(sim.fv(0x28)) - float(sim.fv(0x2A)))
    out, bad = run(s, m, pat, 900, sc, 'kpap: APAP F&P engine with KPAP On', post=post)
    check('  kpap: with the engine at 9.0 cmH2O KPAP takes up to %.2f cmH2O off the command ; the engine state is not disturbed' % max(got), bad == 0 and max(got) > 1.0 and abs(out[-1] - 9.0) < 1e-6,
          'engine target at the end %.3f' % out[-1])


def scenario_menu(symfile):
    sym = {}
    for l in open(symfile).read().splitlines():
        q = l.split()
        if len(q) == 3: sym[q[2]] = int(q[0], 16)
    NAMES = ['CPAP', 'AutoSet', 'APAP', 'S', 'ST', 'T', 'VAuto', 'ASV', 'ASVAuto', 'iVAPS', 'PAC', 'AutoSet for Her'] + (['PCV'] if N_MODES == 14 else []) + ['APAP F&P']
    order = [0, 1, 11, 2, MODE_FP] + list(range(3, 11)) + list(range(12, MODE_FP))           # position on the page -> option
    pos = {o: k for k, o in enumerate(order)}
    print('   page order: ' + ', '.join(NAMES[o] for o in order))
    SET = 0x20018000
    def menu(mode, flag, pcv=0):
        s = Sim(mode=mode, flag=flag); s.vars[V_PCV] = pcv
        s.uc.mem_write(SET, b'\x00' * 0x40); return s
    cur = lambda s: s.uc.mem_read(SET + 4 + 0x15, 1)[0]
    setcur = lambda s, v: s.uc.mem_write(SET + 4 + 0x15, bytes([v]))
    # every stored mode is shown at its position ; choosing every position stores the right mode
    okl = True; okc = True; det = []
    for o in range(12):
        s = menu(o, 0); s.call(sym['fp_set_load'], SET)
        if cur(s) != pos[o]: okl = False; det.append('load %s -> %d' % (NAMES[o], cur(s)))
        s = menu(7, 0); s.call(sym['fp_set_load'], SET); setcur(s, pos[o]); r = s.call(sym['fp_set_commit'], SET)
        if not (s.vars[MOP] == o and s.vars[V_FP] == 0 and s.commits == [o] and cur(s) == pos[o] and r == 1): okc = False; det.append('store %s -> Mode %d commits %s' % (NAMES[o], s.vars[MOP], s.commits))
    check('menu: each of the 12 factory modes, stored, is shown at its position of the new order', okl, ' ; '.join(det))
    check('menu: choosing each of the 12 positions stores that factory mode, flag clear, and the page keeps the position', okc, ' ; '.join(det))
    s = menu(1, 1); s.call(sym['fp_set_load'], SET)
    check('menu: stored AutoSet + flag is shown at position %d (APAP F&P, after APAP)' % pos[MODE_FP], cur(s) == pos[MODE_FP] == 4 and pos[2] == 3 and pos[11] == 2 and s.vars[MOP] == 1 and s.vars[V_FP] == 1, 'position %d' % cur(s))
    s = menu(7, 0); s.call(sym['fp_set_load'], SET); setcur(s, pos[MODE_FP]); r = s.call(sym['fp_set_commit'], SET)
    check('menu: choosing APAP F&P stores Mode = AutoSet + flag ; the factory store never sees option %d' % MODE_FP,
          s.vars[MOP] == 1 and s.vars[V_FP] == 1 and s.commits == [1] and cur(s) == pos[MODE_FP] and r == 1, 'Mode %d flag %d commits %s' % (s.vars[MOP], s.vars[V_FP], s.commits))
    s = menu(1, 1); s.call(sym['fp_set_load'], SET); setcur(s, pos[1]); s.call(sym['fp_set_commit'], SET)
    check('menu: choosing AutoSet from APAP F&P clears the flag', s.vars[MOP] == 1 and s.vars[V_FP] == 0 and s.commits == [1])
    s = menu(1, 1); s.call(sym['fp_set_load'], SET); setcur(s, pos[9]); s.call(sym['fp_set_commit'], SET)
    check('menu: choosing iVAPS from APAP F&P stores Mode 9 and clears the flag', s.vars[MOP] == 9 and s.vars[V_FP] == 0 and s.commits == [9])
    s = menu(MODE_FP, 0); s.call(sym['fp_set_load'], SET)
    check('menu: a stored option %d (must never happen) is put right: Mode = AutoSet + flag' % MODE_FP, s.vars[MOP] == 1 and s.vars[V_FP] == 1 and cur(s) == pos[MODE_FP])
    if N_MODES == 14:                                                    # image with the PCV package: its option still works through the chain
        s = menu(1, 1); s.call(sym['fp_set_load'], SET); setcur(s, pos[12]); s.call(sym['fp_set_commit'], SET)
        check('menu (with PCV): choosing PCV (last position) from APAP F&P stores Mode = PAC + PCV flag and clears the APAP F&P flag',
              pos[12] == 13 and s.vars[MOP] == 10 and s.vars[V_PCV] == 1 and s.vars[V_FP] == 0 and s.commits == [10] and cur(s) == 13, 'Mode %d PCV %d FP %d commits %s' % (s.vars[MOP], s.vars[V_PCV], s.vars[V_FP], s.commits))
        s = menu(10, 0, pcv=1); s.call(sym['fp_set_load'], SET)
        check('menu (with PCV): stored PAC + PCV flag is shown at the PCV position', cur(s) == pos[12])
        setcur(s, pos[MODE_FP]); s.call(sym['fp_set_commit'], SET)
        check('menu (with PCV): choosing APAP F&P from PCV clears the PCV flag', s.vars[MOP] == 1 and s.vars[V_FP] == 1 and s.vars[V_PCV] == 0 and s.commits == [1],
              'Mode %d PCV %d FP %d' % (s.vars[MOP], s.vars[V_PCV], s.vars[V_FP]))
    # the two routines that fetch a text by the option number are given the option, and the position is put back
    seen = []
    s = menu(7, 0); ROW = 0x20018100
    s.uc.hook_add(UC_HOOK_CODE, lambda uc, a_, sz, _: (seen.append(struct.unpack('<I', uc.mem_read(ROW + 0x10, 4))[0]), s._ret(uc)), begin=0x0806ECD2, end=0x0806ECD2)
    okd = True
    for k in range(N_MODES):
        s.uc.mem_write(ROW, b'\x00' * 0x20); s.uc.mem_write(ROW + 0x10, struct.pack('<I', k))
        s.call(sym['fp_opt_draw'], ROW)
        okd &= seen[-1] == order[k] and struct.unpack('<I', s.uc.mem_read(ROW + 0x10, 4))[0] == k
    check('menu: drawing the row at each position of the page gives the factory the option of that position, then puts the position back', okd and len(seen) == N_MODES, str(seen))
    seen2 = []
    s = menu(7, 0)
    s.uc.hook_add(UC_HOOK_CODE, lambda uc, a_, sz, _: (seen2.append(uc.mem_read(SET + 4 + 0x15, 1)[0]), s._ret(uc)), begin=0x0806A692, end=0x0806A692)
    okt = True
    for k in range(N_MODES):
        setcur(s, k); s.call(sym['fp_set_text'], SET)
        okt &= seen2[-1] == order[k] and cur(s) == k
    check('menu: the text of the option being shown is fetched by the option of the position', okt and len(seen2) == N_MODES, str(seen2))


if __name__ == '__main__':
    print('image: %d Mode options ; %s' % (N_MODES, 'APAP F&P present' if PATCHED else 'APAP F&P NOT present'))
    if not PATCHED:
        s = Sim(); pat = Patient(); before = s.state()
        for k in range(100):
            flow, end = pat.flow()
            if end: pat.begin()
            s.tick(flow, 0)
        check('image without the patch: nothing to run (state words untouched, factory steps run)', s.state()[0] == before[0] and s.calls == [100] * 4)
    else:
        scenario_control(); scenario_rules(); scenario_night()
        if struct.unpack_from('<I', img, SLOT_FINAL - BASE)[0] & ~1 != FAB_FINAL:
            scenario_kpap(open(sys.argv[3], 'rb').read() if len(sys.argv) > 3 else None)
        if len(sys.argv) > 2: scenario_menu(sys.argv[2])
    print('RESULT: %s (%d checks, %d failed)' % ('ALL PASSED' if all(results) else 'FAILED', len(results), results.count(False)))
    sys.exit(0 if all(results) else 1)
