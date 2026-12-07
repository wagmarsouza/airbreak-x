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
The reference is src/paplab/kpap.py + respiration.py of the study (copied unchanged to ref/paplab), with the
expiration-time predictor set to a history of one sample, which is what the firmware port implements.

Checks:
  KPAP On, CPAP and AutoSet: relief follows the reference; never negative; never more than min(5, base - 5);
      command never below 5 cmH2O unless the factory command already is.
  controls: KPAP Off; Mode APAP or AutoSet for Her with KPAP On; running modes 3, 4, 6, 8, 9 with KPAP On:
      the command equals the factory command on every pass, and the three scratch words are never written.
Exit code 0 only if every expectation holds.  Needs the unicorn Python package."""
import math, os, random, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'ref'))
from paplab.kpap import KPAPComfort, KPAPConfig                    # noqa: E402
from paplab.respiration import BreathTracker, BreathForecaster     # noqa: E402

BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET, MODULE = 0x2001F000, 0x08000100, 0x20017E90
SLOT, STOCK, VAR_GET = 0x080F93D0, 0x080BC992, 0x08066FC6
KPAP_VAR, MOP_VAR = 0x23D, 0x20D
SCRATCH = (('i', 0x08), ('i', 0x41), ('f', 0x21))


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
    ref = KPAPComfort(KPAPConfig(), tracker=BreathTracker(forecaster=BreathForecaster(history_len=history)))
    res = dict(n=len(flows), maxdiff=0.0, over1=0, over2=0, maxrelief=0.0, minrelief=0.0, budget_bad=0, floor_bad=0, neq=0, mincmd=1e9, stages=set(), rows=[])
    for k, q in enumerate(flows):
        base = base_fn(k * 0.01); term = term_fn(q)
        f = struct.unpack('<f', struct.pack('<f', q))[0]
        stock = a.step(t0 + k, f, base, term, mode)
        cmd = b.step(t0 + k, f, base, term, mode)
        snap = ref.update(k * 0.01, f, struct.unpack('<f', struct.pack('<f', base))[0])
        relief = stock - cmd
        d = abs(relief - snap.relief_cm) if stock > 5.0 else 0.0     # the port applies the relief to the command; the model to the base
        res['maxdiff'] = max(res['maxdiff'], d); res['over1'] += d > 0.16; res['over2'] += d > 0.31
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
            print('  %s  %-58s relief max %.3f, vs reference: max diff %.3f cmH2O, passes off by more than 0.16: %d, more than 0.31: %d of %d; '
                  'budget / floor violations %d / %d; lowest command %.3f' % ('PASS' if ok else 'FAIL', name, r['maxrelief'], r['maxdiff'], r['over1'], r['over2'], r['n'],
                                                                             r['budget_bad'], r['floor_bad'], r['mincmd']))
        else:
            ok = r['neq'] == 0 and not r['scratch_written']
            print('  %s  %-58s command differs from the factory command on %d of %d passes; scratch words written: %s; settings read %d times' % (
                'PASS' if ok else 'FAIL', name, r['neq'], r['n'], 'yes' if r['scratch_written'] else 'no', r['asked']))
        ok_all &= ok
        return r

    print('KPAP On, relief compared with the reference model:')
    r = report('CPAP 10 cmH2O, regular breathing (study signal)', run(plain, patched, regular, lambda t: 10.0, 1, 1, 0, csv=csv), True, 0.35)
    if csv:
        with open(csv, 'w', newline=chr(10)) as f:
            f.write('t_s;flow_lpm;base_cm;factory_command_cm;kpap_command_cm;reference_target_cm;reference_stage' + chr(10))
            for row in r['rows']: f.write('%.2f;%.3f;%.3f;%.4f;%.4f;%.4f;%s' % row + chr(10))
    report('CPAP 7.5 cmH2O, regular breathing', run(plain, patched, regular, lambda t: 7.5, 1, 1, 0), True, 0.35)
    report('CPAP 6.0 cmH2O, regular breathing', run(plain, patched, regular, lambda t: 6.0, 1, 1, 0), True, 0.35)
    report('AutoSet, base rising 6 -> 14 cmH2O over 180 s', run(plain, patched, regular, lambda t: 6.0 + 8.0 * t / 180.0, 2, 1, 1), True, 0.35)
    report('AutoSet 12 cmH2O, study signal with two low-flow periods', run(plain, patched, events, lambda t: 12.0, 2, 1, 1), True, 0.35)
    report('AutoSet 11 cmH2O, irregular breathing', run(plain, patched, irregular, lambda t: 11.0, 2, 1, 1), True, 0.6)
    report('CPAP 7 cmH2O with a factory relief term of -3 in expiration', run(plain, patched, regular, lambda t: 7.0, 1, 1, 0, term_fn=lambda q: -3.0 if q < 0 else 0.0), True, None)
    garbage = (struct.pack('<I', 0x0001A2B3), struct.pack('<I', 0x00C80190), struct.pack('<I', 0x80000123))
    report('CPAP 10, scratch words holding data of another feature at start', run(plain, patched, regular, lambda t: 10.0, 1, 1, 0, prefill=garbage), True, 0.35)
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
    print('for information, the same CPAP 10 run against the reference with its default predictor (median of 7):')
    r = run(plain, patched, regular, lambda t: 10.0, 1, 1, 0, history=7)
    print('        max diff %.3f cmH2O, passes off by more than 0.16: %d of %d' % (r['maxdiff'], r['over1'], r['n']))
    print('RESULT: %s' % ('ALL PASSED' if ok_all else 'FAILURES'))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
