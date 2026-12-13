#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test of the KPAP patch in Unicorn: the firmware's own final-pressure routine together with the injected code,
compared pass by pass with the reference model of the study package.

    python unit_test_kpap.py <unpatched image> <patched image> [--csv <file>]

Both images are run in lockstep with the same inputs. One pass = 10 ms: the therapy clock (ivar 0x00), the patient
flow (fvar 0x25), the therapy pressure (fvar 0x2D), the support / relief term (fvar 0x29), the pressure ceiling
(fvar 0x0D) and the running mode (ivar 0x6F) are written to the therapy variables, then the routine that the method
table entry 0x080F93D0 points at is called, as the firmware does every pass: in the unpatched image that is the
factory routine 0x080BC992, in the patched image the injected kp_pressure_final, which calls 0x080BC992 itself.
The result is the final pressure command (fvar 0x2A). Only variable_get_by_id (0x08066FC6) is replaced by a stand-in
that answers the KPAP setting (0x23D) and the Mode setting (0x20D) chosen by each scenario.

"relief" below = command of the unpatched image - command of the patched image.
The reference is the model without any time (RefKpap below; the same rules as comfort_flow_model.Kpap, with the packing of
the payload): the relief follows the flow of the moment and the volume of the breath in course.

    python unit_test_kpap.py <unpatched image> <patched image> [<an older patched image, as a control of the closed loop>]

Closed loop: the patched image runs with a one-compartment lung (resistance, compliance, effort only in inspiration); the
pressure it commands changes the flow it reads. Counted: inspirations the layer sees for each real breath (it must be 1).

Checks:
  KPAP On, CPAP and AutoSet: relief follows the reference; never negative; never more than min(5, base - 5);
      command never below 5 cmH2O unless the factory command already is.
  controls: KPAP Off; Mode APAP or AutoSet for Her with KPAP On; running modes 3, 4, 6, 8, 9 with KPAP On:
      the command equals the factory command on every pass, and the three scratch words are never written.
Exit code 0 only if every expectation holds.  Needs the unicorn Python package."""
import math, os, random, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
F = np.float32

BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET, MODULE = 0x2001F000, 0x08000100, 0x20017E90
SLOT, STOCK, VAR_GET = 0x080F93D0, 0x080BC992, 0x08066FC6
KPAP_VAR, MOP_VAR = 0x23D, 0x20D
SCRATCH = (('i', 0x08), ('i', 0x41), ('f', 0x21), ('f', 0xAD))


def _pack(x, scale, mx):
    v = F(F(x) * F(scale) + F(0.5))
    return 0 if v <= 0 else mx if v >= mx else int(v)


class Snap:
    def __init__(self, relief, stage): self.relief_cm = relief; self.stage = stage


class RefKpap:
    """kp_step() of src/kpap.c, in single precision and with the same packing of the state"""
    def __init__(self): self.valid = False

    def update(self, t, flow, base):
        flow = F(flow); base = F(base)
        if not self.valid:
            self.phase = 0; self.peak = 0; self.cpos = self.cneg = self.acc = self.vt = self.qpk = self.vpk = self.top = self.prev = F(0.0); self.valid = True
        a = b = F(0.0)
        if base > F(5.0):
            x = F(base - F(5.0))
            if x >= F(5.0): a, b = F(2.0), F(3.0)
            else:
                T = ((0, 1, 1, 2, 2, 2), (0, 0, 1, 1, 2, 3)); k = int(x); fr = F(x - F(k))
                a = F(F(T[0][k]) + F(T[0][k + 1] - T[0][k]) * fr); b = F(F(T[1][k]) + F(T[1][k + 1] - T[1][k]) * fr)
            budget = min(F(base - F(5.0)), F(5.0)); a = min(a, budget); b = min(b, F(budget - a))
        dv = F(flow * F(1.0 / 6.0))
        if flow > F(1.3): self.cpos = F(self.cpos + dv); self.cneg = F(0.0)
        elif flow < F(-1.3): self.cneg = F(self.cneg - dv); self.cpos = F(0.0)
        if self.phase == 1 and flow > 0: self.acc = F(self.acc + dv)
        elif self.phase == 2 and flow < 0: self.acc = F(self.acc - dv)
        if self.phase != 1 and self.cpos >= F(17.5): self.phase = 1; self.acc = self.cpos; self.qpk = flow; self.peak = 0
        elif self.phase == 1 and self.cneg >= F(15.0) and self.acc >= F(50.0): self.phase = 2; self.vt = self.acc; self.acc = self.cneg; self.top = self.prev
        elif self.phase == 0 and self.cneg >= F(15.0): self.phase = 2; self.vt = F(0.0); self.acc = F(0.0); self.top = F(0.0)
        target = F(0.0)
        if self.phase == 1:
            if flow > self.qpk: self.qpk = flow
            if not self.peak and self.acc >= F(60.0) and flow > 0 and flow <= F(F(0.85) * self.qpk): self.peak = 1; self.vpk = self.acc
            x = F(self.acc * F(1.0 / 60.0)); target = F(a * (x if x < 1 else F(1.0)))
            if self.peak:
                x = F(F(self.acc - self.vpk) * F(1.0 / 100.0)); target = F(target + F(b * (x if x < 1 else F(1.0))))
        elif self.phase == 2 and self.vt > 0:
            x = F(self.acc / (self.vt if self.vt > F(100.0) else F(100.0)))
            target = self.top if x <= F(0.60) else F(F(self.top * F(F(0.95) - x)) * F(1.0 / (F(0.95) - F(0.60)))) if x < F(0.95) else F(0.0)
        if target > F(a + b): target = F(a + b)
        d = F(target - self.prev)
        d = F(0.66) if d > F(0.66) else F(-0.66) if d < F(-0.66) else d
        prev = F(self.prev + d)
        if prev < 0: prev = F(0.0)
        if prev > F(a + b): prev = F(a + b)
        # what the next pass reads back from the four words
        self.cpos = F(_pack(self.cpos, 8.0, 0xFF) * 0.125); self.cneg = F(_pack(self.cneg, 8.0, 0xFF) * 0.125)
        self.acc = F(_pack(self.acc, 16.0, 0xFFFF) * 0.0625); self.vt = F(_pack(self.vt, 16.0, 0xFFFF) * 0.0625)
        self.qpk = F(_pack(self.qpk, 64.0, 0x1FFF) / 64.0); self.vpk = F(_pack(self.vpk, 16.0, 0xFFFF) * 0.0625)
        self.top = F(_pack(self.top, 4096.0, 0xFFFF) / 4096.0); self.prev = F(_pack(prev, 4096.0, 0xFFFF) / 4096.0)
        return Snap(float(prev), self.phase)


def closed_loop(img, base, period, ti, effort, R, C, mop=1, mode=2, breaths=10, tau=0.06, extra_vars=None):
    """the patched image with a lung in the loop; returns the inspirations seen per real breath (after the first four) and the lowest command"""
    s = Sim(img); s.vars = {KPAP_VAR: 1, MOP_VAR: mop}
    if extra_vars: s.vars.update(extra_vars)
    w0 = ('i', 0x08) if mop <= 1 else ('i', 0x65)
    paw = base; V = base * C; out = []; last = 0; n_on = 0; N = int(period * 100); lo = base
    for k in range(breaths * N):
        tb = (k % N) * 0.01
        if k % N == 0:
            if k: out.append(n_on)
            n_on = 0
        pm = effort * math.sin(math.pi * tb / ti) if tb < ti else 0.0
        q = 0.0
        for _ in range(10):
            q = (paw + pm - V / C) / R; V += q * 0.001
        f = struct.unpack('<f', struct.pack('<f', q * 60.0))[0]
        cmd = s.step(5000 + k, f, base, 0.0, mode)
        paw += (cmd - paw) * (0.01 / tau)
        w = struct.unpack('<I', s.raw(*w0))[0]
        ph = (w >> PHASE_SHIFT) & 3
        if ph == 1 and last != 1: n_on += 1
        last = ph; lo = min(lo, cmd)
    return out[4:], lo


PHASE_SHIFT = 11          # bits of the phase in the first state word (21 in the packages before 2026-11-29)
LUNGS = (('asleep 15/min, R 9 C 0.06', dict(period=4.0, ti=1.6, effort=6.0, R=9.0, C=0.06)), ('awake 10/min, R 4 C 0.08', dict(period=6.0, ti=1.8, effort=7.0, R=4.0, C=0.08)),
         ('awake 8/min, R 4 C 0.08', dict(period=7.5, ti=2.0, effort=7.0, R=4.0, C=0.08)), ('awake 6/min, R 3 C 0.10', dict(period=10.0, ti=3.0, effort=8.0, R=3.0, C=0.10)))


class Sim:
    def __init__(self, d):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, d)
        uc.mem_map(0x20000000, 0x20000)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.entry = struct.unpack('<I', d[SLOT - BASE:SLOT - BASE + 4])[0] & ~1
        self.patched = self.entry != STOCK
        self.vars = {}; self.asked = 0
        uc.hook_add(UC_HOOK_CODE, self._hook, begin=VAR_GET, end=VAR_GET)

    def _hook(self, uc, addr, size, _):
        self.asked += 1
        uc.reg_write(UC_ARM_REG_R0, self.vars.get(uc.reg_read(UC_ARM_REG_R0), 0))
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<i', v))
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', v))
    def fv(self, n): return struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0]
    def raw(self, kind, n): return bytes(self.uc.mem_read((IV if kind == 'i' else FV) + 4 * n, 4))
    def sraw(self, kind, n, b): self.uc.mem_write((IV if kind == 'i' else FV) + 4 * n, b)

    def step(self, tick, flow, base, term, mode, ceiling=30.0):
        self.siv(0x00, tick); self.siv(0x6F, mode)
        self.sfv(0x25, flow); self.sfv(0x2D, base); self.sfv(0x29, term); self.sfv(0x0D, ceiling); self.sfv(0x34, 0.0)
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, MODULE)
        uc.emu_start(self.entry | 1, RET, count=200000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'the routine did not return'
        return self.fv(0x2A)


def study_flow(t, ti=1.60, te=2.55, peak_in=35.0, peak_out=31.0, events=()):
    """Piecewise half-sine of the study (simulation.synthetic_flow)."""
    phase = t % (ti + te)
    q = peak_in * math.sin(math.pi * phase / ti) if phase < ti else -peak_out * math.sin(math.pi * (phase - ti) / te)
    for a, b, mult in events:
        if a <= t < b: q *= mult
    return q


def irregular_flow(seed, seconds):
    """Breaths with random inspiration / expiration times and amplitudes; returns one sample per 10 ms."""
    rnd = random.Random(seed); out = []
    while len(out) < seconds * 100:
        ti = rnd.uniform(1.0, 2.2); te = rnd.uniform(1.6, 3.6); amp = rnd.uniform(18.0, 45.0)
        n1 = int(ti * 100); n2 = int(te * 100)
        out += [amp * math.sin(math.pi * k / n1) for k in range(n1)]
        out += [-0.85 * amp * math.sin(math.pi * k / n2) for k in range(n2)]
    return out[:seconds * 100]


def run(img_plain, img_patched, flows, base_fn, mode, kpap, mop, term_fn=lambda q: 0.0, history=1, t0=5000, prefill=None, csv=None):
    a = Sim(img_plain); b = Sim(img_patched)
    for s in (a, b): s.vars = {KPAP_VAR: kpap, MOP_VAR: mop}
    if prefill:
        for (kind, n), raw in zip(SCRATCH, prefill): b.sraw(kind, n, raw); a.sraw(kind, n, raw)
    before = [b.raw(k, n) for k, n in SCRATCH]
    ref = RefKpap()
    res = dict(n=len(flows), maxdiff=0.0, over1=0, over2=0, maxrelief=0.0, minrelief=0.0, budget_bad=0, floor_bad=0, neq=0, mincmd=1e9, stages=set(), rows=[])
    for k, q in enumerate(flows):
        base = base_fn(k * 0.01); term = term_fn(q)
        f = struct.unpack('<f', struct.pack('<f', q))[0]
        stock = a.step(t0 + k, f, base, term, mode)
        cmd = b.step(t0 + k, f, base, term, mode)
        snap = ref.update(k * 0.01, f, struct.unpack('<f', struct.pack('<f', base))[0])
        relief = stock - cmd
        d = abs(relief - snap.relief_cm) if stock - snap.relief_cm > 5.0 else 0.0     # the command is never taken below 5 cmH2O
        res['maxdiff'] = max(res['maxdiff'], d); res['over1'] += d > 0.002; res['over2'] += d > 0.01
        res['maxrelief'] = max(res['maxrelief'], relief); res['minrelief'] = min(res['minrelief'], relief)
        res['budget_bad'] += relief > max(0.0, min(5.0, base - 5.0)) + 1e-4
        res['floor_bad'] += cmd < min(stock, 5.0) - 1e-5
        res['neq'] += stock != cmd
        res['mincmd'] = min(res['mincmd'], cmd)
        res['stages'].add(snap.stage)
        if csv is not None: res['rows'].append((k * 0.01, f, base, stock, cmd, base - snap.relief_cm, snap.stage))
    res['scratch_written'] = [b.raw(kk, n) for kk, n in SCRATCH] != before
    res['asked'] = b.asked; res['patched'] = b.patched; res['plain_patched'] = a.patched
    return res


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    csv = sys.argv[sys.argv.index('--csv') + 1] if '--csv' in sys.argv else None
    if csv in args: args.remove(csv)
    plain = open(args[0], 'rb').read(); patched = open(args[1], 'rb').read()
    ok_all = True
    print('unpatched: %s' % os.path.basename(args[0])); print('patched:   %s' % os.path.basename(args[1]))
    regular = [study_flow(k * 0.01) for k in range(18000)]
    events = [study_flow(k * 0.01, events=((53.0, 78.0, 0.07), (119.0, 143.0, 0.34))) for k in range(18000)]
    irregular = irregular_flow(7, 180)

    def report(name, r, expect_relief, tol=None):
        nonlocal ok_all
        if expect_relief:
            ok = (r['patched'] and not r['plain_patched'] and r['minrelief'] >= -1e-5 and r['budget_bad'] == 0 and r['floor_bad'] == 0
                  and r['maxrelief'] > 0.5 and (tol is None or r['maxdiff'] <= tol))
            print('  %s  %-58s relief max %.3f, vs reference: max diff %.3f cmH2O, passes off by more than 0.002: %d, more than 0.01: %d of %d; '
                  'budget / floor violations %d / %d; lowest command %.3f' % ('PASS' if ok else 'FAIL', name, r['maxrelief'], r['maxdiff'], r['over1'], r['over2'], r['n'],
                                                                             r['budget_bad'], r['floor_bad'], r['mincmd']))
        else:
            ok = r['neq'] == 0 and not r['scratch_written']
            print('  %s  %-58s command differs from the factory command on %d of %d passes; scratch words written: %s; settings read %d times' % (
                'PASS' if ok else 'FAIL', name, r['neq'], r['n'], 'yes' if r['scratch_written'] else 'no', r['asked']))
        ok_all &= ok
        return r

    print('KPAP On, relief compared with the reference model:')
    r = report('CPAP 10 cmH2O, regular breathing (study signal)', run(plain, patched, regular, lambda t: 10.0, 1, 1, 0, csv=csv), True, 0.002)
    if csv:
        with open(csv, 'w', newline=chr(10)) as f:
            f.write('t_s;flow_lpm;base_cm;factory_command_cm;kpap_command_cm;reference_target_cm;reference_stage' + chr(10))
            for row in r['rows']: f.write('%.2f;%.3f;%.3f;%.4f;%.4f;%.4f;%s' % row + chr(10))
    report('CPAP 7.5 cmH2O, regular breathing', run(plain, patched, regular, lambda t: 7.5, 1, 1, 0), True, 0.002)
    report('CPAP 6.0 cmH2O, regular breathing', run(plain, patched, regular, lambda t: 6.0, 1, 1, 0), True, 0.002)
    report('AutoSet, base rising 6 -> 14 cmH2O over 180 s', run(plain, patched, regular, lambda t: 6.0 + 8.0 * t / 180.0, 2, 1, 1), True, 0.002)
    report('AutoSet 12 cmH2O, study signal with two low-flow periods', run(plain, patched, events, lambda t: 12.0, 2, 1, 1), True, 0.002)
    report('AutoSet 11 cmH2O, irregular breathing', run(plain, patched, irregular, lambda t: 11.0, 2, 1, 1), True, 0.002)
    report('CPAP 7 cmH2O with a factory relief term of -3 in expiration', run(plain, patched, regular, lambda t: 7.0, 1, 1, 0, term_fn=lambda q: -3.0 if q < 0 else 0.0), True, None)
    garbage = (struct.pack('<I', 0x0001A2B3), struct.pack('<I', 0x00C80190), struct.pack('<I', 0x80000123))
    report('CPAP 10, scratch words holding data of another feature at start', run(plain, patched, regular, lambda t: 10.0, 1, 1, 0, prefill=garbage), True, None)
    print('pressure at or below 5 cmH2O (no relief allowed):')
    for b in (5.0, 4.0):
        r = run(plain, patched, regular, lambda t, b=b: b, 1, 1, 0)
        ok = r['neq'] == 0; ok_all &= ok
        print('  %s  CPAP %.1f cmH2O: command differs from the factory command on %d of %d passes' % ('PASS' if ok else 'FAIL', b, r['neq'], r['n']))
    print('controls (the command must equal the factory command on every pass):')
    short = regular[:6000]
    report('KPAP Off, CPAP', run(plain, patched, short, lambda t: 10.0, 1, 0, 0), False)
    report('KPAP Off, AutoSet', run(plain, patched, short, lambda t: 10.0, 2, 0, 1), False)
    report('KPAP On, Mode APAP (running mode 2)', run(plain, patched, short, lambda t: 10.0, 2, 1, 2), False)
    report('KPAP On, Mode AutoSet for Her (running mode 2)', run(plain, patched, short, lambda t: 10.0, 2, 1, 11), False)
    for mode, nm in ((3, 'VAuto'), (4, 'S / ST / PAC'), (6, 'iVAPS'), (8, 'S with Easy-Breathe'), (9, 'ASV'), (0, 'therapy off')):
        r = report('KPAP On, running mode %d (%s)' % (mode, nm), run(plain, patched, short, lambda t: 10.0, mode, 1, 0,
                                                                     term_fn=lambda q: 2.0 if q > 0 else -1.0), False)
        if r['asked']: ok_all = False; print('        FAIL: the settings were read in a mode the layer does not serve')
    print('closed loop with a lung (inspirations the layer sees for each real breath: it must be 1.00 everywhere):')
    for name, kw in LUNGS:
        row = []; bad = 0
        for tau in (0.06, 0.30):
            for b in (7.0, 9.0, 12.0, 15.0):
                o, lo = closed_loop(patched, b, tau=tau, **kw); m = sum(o) / len(o); row.append(m); bad += abs(m - 1.0) > 1e-9
        ok_all &= bad == 0
        print('  %s  %-26s pressure follows the command in 0.06 s / 0.30 s, base 7, 9, 12, 15: %s' % ('PASS' if bad == 0 else 'FAIL', name, ' '.join('%.2f' % x for x in row)))
    if len(args) > 2:                                               # control: the package before 2026-11-29 cycles by itself
        global PHASE_SHIFT
        old = open(args[2], 'rb').read(); PHASE_SHIFT = 21; worst = 0.0
        for name, kw in LUNGS:
            for b in (9.0, 12.0):
                o, lo = closed_loop(old, b, **kw); worst = max(worst, sum(o) / len(o))
        PHASE_SHIFT = 11
        ok = worst > 1.5; ok_all &= ok
        print('  %s  control, the older package in the same loop: up to %.2f inspirations seen per breath (the test tells the two apart)' % ('PASS' if ok else 'FAIL', worst))
    print('RESULT: %s' % ('ALL PASSED' if ok_all else 'FAILURES'))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
