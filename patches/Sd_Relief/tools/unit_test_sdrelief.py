#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit test of the "relief on the card" patch, run in Unicorn with the instructions of the two images.

    python unit_test_sdrelief.py <patched image> <input image>

Every scenario is run twice, pass by pass of 10 ms, with the same breathing: once in the input image and once in the
patched one. In each pass the routine at the pointer 0x080F886C (expiratory relief) and then the routine at the pointer
0x080F93D0 (final pressure command) are executed from the image, with whatever they call: the routines of the APAP
Lowenstein and KairosPAP packages and the factory routines 0x080BC080 and 0x080BC992 themselves. The only stand-in is
variable_get_by_id (a table set by the test).
Checked on EVERY pass:
  - all therapy variables (integer and float, 0x800 bytes from 0x2000E750) and the object of the relief module are equal
    in the two images, except float variable 0x91 (the expiratory pressure the card records);
  - float variable 0x91 of the patched image has the value the scenario expects;
and per scenario that the value recorded agrees with the lowest pressure command actually produced in a breath.
Exit code 0 only if every expectation holds."""
import math, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *
import numpy as np

F = np.float32
BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET, MODULE, MODULE2 = 0x2001F000, 0x08000100, 0x20017000, 0x20017400
SLOT_EPR, SLOT_FINAL, VAR_GET = 0x080F886C, 0x080F93D0, 0x08066FC6
MOP, V_SOFT, V_LVL, V_KPAP, V_FP = 0x20D, 0x23A, 0x23B, 0x23D, 0x98
HPA = F(1.0197)
results = []


def check(name, cond, detail=''):
    results.append(bool(cond)); print('%-4s %s%s' % ('ok' if cond else 'FAIL', name, ('  [' + detail + ']') if detail else ''))


class Sim:
    def __init__(self, image, mop, mode, p, vars_, epr_state=0, epr_target=0.0):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, image)
        uc.mem_map(0x20000000, 0x20000)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.epr = struct.unpack_from('<I', image, SLOT_EPR - BASE)[0] & ~1
        self.final = struct.unpack_from('<I', image, SLOT_FINAL - BASE)[0] & ~1
        self.vars = dict(vars_); self.vars[MOP] = mop
        uc.hook_add(UC_HOOK_CODE, self._get, begin=VAR_GET, end=VAR_GET)
        self.siv(0x6F, mode); self.siv(0, 100000)
        for n, v in ((0x2D, p), (0x28, p), (0x0A, 4.0), (0x09, 20.0), (0x0D, 30.0), (0x0B, 3.0)): self.sfv(n, v)
        # factory EPR: state byte, floor of the relief (4.0), EPR level (float variable 0xD1) and "EPR full time" (integer variable 0x70 = 2)
        uc.mem_write(MODULE + 0x15, bytes([epr_state])); uc.mem_write(MODULE + 0x1C, struct.pack('<f', 4.0))
        self.sfv(0xD1, epr_target); self.siv(0x70, 2 if epr_state else 0)
        self.pre = {0x08: 0, 0x65: 0}

    def _get(self, uc, addr, size, _):
        uc.reg_write(UC_ARM_REG_R0, self.vars.get(uc.reg_read(UC_ARM_REG_R0) & 0xFFFF, 0) & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<I', v & 0xFFFFFFFF))
    def iv(self, n): return struct.unpack('<I', self.uc.mem_read(IV + 4 * n, 4))[0]
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', float(v)))
    def fv(self, n): return F(struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0])

    def call(self, fn, r0):
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, r0)
        uc.emu_start(fn | 1, RET, count=200000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine %08X did not return' % fn

    def tick(self, flow):
        self.pre = {0x08: self.iv(0x08), 0x65: self.iv(0x65)}      # the KPAP state words as the relief routine of this pass finds them
        self.siv(0, self.iv(0) + 1); self.sfv(0x25, flow); self.sfv(0x20, 1.0 if flow > 0 else 0.0)
        self.call(self.epr, MODULE); self.call(self.final, MODULE2)

    def snapshot(self):
        """(all therapy words with float variable 0x91 blanked, the relief module object)"""
        m = bytearray(self.uc.mem_read(IV, 0x800)); o = FV - IV + 4 * 0x91
        m[o:o + 4] = b'\0\0\0\0'
        return bytes(m), bytes(self.uc.mem_read(MODULE, 0x40))


def flow_at(k, period=400, peak=30.0, apnea=None):
    """half sines, 10 ms per pass: inspiration 40 % of the period; apnea = (first pass, last pass) with no flow"""
    if apnea and apnea[0] <= k < apnea[1]: return 0.0
    j = k % period; ti = int(period * 0.4); te = period - ti
    return peak * math.sin(math.pi * (j + 0.5) / ti) if j < ti else -0.6 * peak * ti / te * math.sin(math.pi * (j - ti + 0.5) / te)


def soft_depth(level, p):
    d = [[F(1.0) * HPA, F(1.3) * HPA, F(1.6) * HPA], [F(2.0) * HPA, F(2.5) * HPA, F(3.0) * HPA]][level >= 2][0 if p < F(8.0) * HPA else 1 if p < F(12.0) * HPA else 2]
    d = min(d, F(p) - F(4.0))
    return max(d, F(0.0))


def kpap_depth(p):
    return F(min(max(p - 5.0, 0.0), 5.0))


def run(name, mop, mode, p, vars_, passes=2400, expect=None, epr_state=0, epr_target=0.0, apnea=None, lowest_tol=None):
    """expect(sim_new, k, value in the input image) -> value float variable 0x91 must have in the patched image after pass k, or None for 'as in the input image'"""
    a = Sim(IMG_IN, mop, mode, p, vars_, epr_state, epr_target); b = Sim(IMG_NEW, mop, mode, p, vars_, epr_state, epr_target)
    same = True; ok91 = True; worst = 0.0; bad = None; lowered = 0; lo_cmd = []; rec = []; changed = False
    for k in range(passes):
        f = flow_at(k, apnea=apnea)
        a.tick(f); b.tick(f)
        if a.snapshot() != b.snapshot():
            if same: bad = 'pass %d' % k
            same = False
        e_in, e_new = a.fv(0x91), b.fv(0x91)
        want = expect(b, k, e_in) if expect else None
        if want is None: want = e_in
        d = abs(float(e_new) - float(want))
        if d > 2e-5:
            if ok91: bad = 'pass %d: 0x91 = %.5f, expected %.5f (input image %.5f)' % (k, e_new, want, e_in)
            ok91 = False
        worst = max(worst, d)
        if float(e_new) < float(e_in) - 1e-6: lowered += 1
        if float(e_new) != float(e_in): changed = True
        lo_cmd.append(float(b.fv(0x2A))); rec.append(float(e_new))
    check('%s: therapy variables and module object equal in the two images on every pass' % name, same, bad or '')
    check('%s: float variable 0x91 as expected on every pass' % name, ok91, bad or 'largest difference %.6f ; lowered in %d of %d passes' % (worst, lowered, passes))
    if lowest_tol is not None:
        lows = [min(lo_cmd[s:s + 400]) for s in range(800, passes - 400, 400)]; recs = [rec[s + 399] for s in range(800, passes - 400, 400)]
        dd = max(abs(x - y) for x, y in zip(lows, recs))
        check('%s: the value recorded is the lowest pressure command of each breath (within %.2f)' % (name, lowest_tol), dd <= lowest_tol,
              'breaths %d ; recorded %.3f ; lowest command %.3f ; largest difference %.3f' % (len(lows), recs[-1], lows[-1], dd))
    return changed, lowered, rec, lo_cmd


if __name__ == '__main__':
    IMG_NEW = open(sys.argv[1], 'rb').read(); IMG_IN = open(sys.argv[2], 'rb').read()
    new_epr = struct.unpack_from('<I', IMG_NEW, SLOT_EPR - BASE)[0]; old_epr = struct.unpack_from('<I', IMG_IN, SLOT_EPR - BASE)[0]
    check('the pointer 0x080F886C changed and nothing else outside the new area and the two checksums',
          new_epr != old_epr and all(IMG_NEW[i] == IMG_IN[i] for i in range(len(IMG_IN))
                                     if not (0x3BE00 <= i < 0x3C000 or SLOT_EPR - BASE <= i < SLOT_EPR - BASE + 4 or i in (0x3FFFE, 0x3FFFF, 0xFFFFE, 0xFFFFF))),
          '0x%08X -> 0x%08X' % (old_epr, new_epr))
    OFF = {V_SOFT: 1, V_LVL: 0, V_KPAP: 0}

    # ---- controls: neither softPAP nor KPAP acting -> the patched image writes nothing
    for name, mop, mode, kw in (('control AutoSet, factory EPR off', 1, 2, {}),
                                ('control AutoSet, factory EPR acting (level 3)', 1, 2, dict(epr_state=1, epr_target=3.0)),
                                ('control AutoSet, factory EPR leaving (state 2, level 3)', 1, 2, dict(epr_state=2, epr_target=3.0)),
                                ('control CPAP', 0, 1, {}),
                                ('control AutoSet for Her', 11, 2, {}),
                                ('control Mode APAP, softPAP Off', 2, 2, {}),
                                ('control ASV (running mode 7), settings as if softPAP and KPAP were On', 7, 7, dict(v={V_SOFT: 0, V_LVL: 2, V_KPAP: 1})),
                                ('control S (running mode 4), KPAP On', 3, 4, dict(v={V_SOFT: 0, V_LVL: 2, V_KPAP: 1}))):
        v = kw.pop('v', OFF)
        changed, lowered, rec, _ = run(name, mop, mode, 10.0, v, passes=1200, **kw)
        check('%s: float variable 0x91 never differs from the input image' % name, not changed, 'last value %.3f' % rec[-1])
        if 'acting' in name: check('%s: the factory routine really reports its lowered target (10.0 - 3.0)' % name, abs(rec[-1] - 7.0) < 1e-6 and abs(rec[600] - 7.0) < 1e-6)

    # ---- softPAP (Mode APAP): recorded = therapy pressure - depth of the level while the breathing is followed
    for level in (1, 2, 3):
        for p_hpa in (6.0, 10.0, 14.0):
            p = F(p_hpa) * HPA

            def exp(s, k, e_in, level=level, p=p):
                w = s.iv(0x41)
                return F(p - soft_depth(level, p)) if (w >> 31) and (w & 3) else None
            changed, lowered, rec, cmd = run('softPAP level %d at %.0f hPa' % (level, p_hpa), 2, 2, p, {V_SOFT: 0, V_LVL: level - 1, V_KPAP: 0}, expect=exp, lowest_tol=0.02)
            check('softPAP level %d at %.0f hPa: lowered in almost every pass (%d of 2400), by %.3f cmH2O' % (level, p_hpa, lowered, float(p) - rec[-1]),
                  lowered > 2300 and abs((float(p) - rec[-1]) - float(soft_depth(level, p))) < 1e-4)
    # at 4.5 cmH2O the depth is limited by the floor of 4.0
    p = F(4.5)
    run('softPAP level 2 at 4.5 cmH2O (floor 4.0)', 2, 2, p, {V_SOFT: 0, V_LVL: 1, V_KPAP: 0},
        expect=lambda s, k, e_in: F(4.0) if (s.iv(0x41) >> 31) and (s.iv(0x41) & 3) else None, lowest_tol=0.02)
    # breathing stops for 12 s: after 2.7 s without flow the record goes back to the therapy pressure, and down again when breathing returns
    p = F(10.0) * HPA

    def exp_apnea(s, k, e_in):
        w = s.iv(0x41)
        return F(p - soft_depth(2, p)) if (w >> 31) and (w & 3) else None
    changed, lowered, rec, cmd = run('softPAP level 2, apnea of 12 s', 2, 2, p, {V_SOFT: 0, V_LVL: 1, V_KPAP: 0}, passes=3600, expect=exp_apnea, apnea=(1200, 2400))
    check('softPAP, apnea: record equal to the therapy pressure from 2.7 s into the apnea until breathing returns, lowered before and after',
          abs(rec[1150] - (float(p) - float(soft_depth(2, p)))) < 1e-4 and all(abs(x - float(p)) < 1e-6 for x in rec[1200 + 300:2400]) and abs(rec[3000] - rec[1150]) < 1e-6,
          'before %.3f ; during %.3f ; after %.3f' % (rec[1150], rec[2000], rec[3000]))

    # ---- KPAP: recorded = (what it would be) - min(5, pressure - 5), never below 5, while the breathing is followed
    for name, mop, mode, word, extra in (('KPAP in Mode CPAP', 0, 1, 0x08, {}), ('KPAP in Mode AutoSet', 1, 2, 0x08, {}), ('KPAP in Mode APAP F&P', 1, 2, 0x08, {V_FP: 1}),
                                         ('KPAP in Mode AutoSet for Her', 11, 2, 0x65, {}), ('KPAP in Mode APAP, softPAP Off', 2, 2, 0x65, {})):
        for p in (4.5, 6.0, 8.5, 12.0):
            v = {V_SOFT: 1, V_LVL: 0, V_KPAP: 1}; v.update(extra)

            def exp(s, k, e_in, p=p, word=word):
                if not (s.pre[word] >> 21) & 3 or p <= 5.0: return None
                return F(max(F(p) - kpap_depth(p), F(5.0)))
            changed, lowered, rec, cmd = run('%s at %.1f' % (name, p), mop, mode, p, v, expect=exp, lowest_tol=(0.05 if p > 5.0 else 1e-6))
            check('%s at %.1f: %s' % (name, p, 'lowered by %.2f in %d of 2400 passes' % (p - rec[-1], lowered) if p > 5.0 else 'no relief below 5 cmH2O, record untouched'),
                  (lowered > 2300 and abs((p - rec[-1]) - float(kpap_depth(p))) < 1e-4) if p > 5.0 else not changed)
    # KPAP together with the factory EPR acting (target 2 below the pressure): both are in the record
    p = 12.0
    changed, lowered, rec, cmd = run('KPAP in Mode AutoSet with the factory EPR acting (level 2)', 1, 2, p, {V_SOFT: 1, V_LVL: 0, V_KPAP: 1}, epr_state=1, epr_target=2.0,
        expect=lambda s, k, e_in: F(max(F(e_in) - kpap_depth(p), F(5.0))) if (s.pre[0x08] >> 21) & 3 and float(e_in) > 5.0 else None)
    check('KPAP with the factory EPR: record %.3f = pressure 12.0 - EPR 2.0 - KPAP 5.0, lowered in %d of 2400 passes' % (rec[-1], lowered), lowered > 2300 and abs(rec[-1] - 5.0) < 1e-6)
    # KPAP and softPAP together in Mode APAP
    p = F(12.0) * HPA

    def exp_both(s, k, e_in):
        w = s.iv(0x41); e = F(p)
        if (w >> 31) and (w & 3): e = F(p - soft_depth(3, p))
        if (s.pre[0x65] >> 21) & 3 and e > 5.0: e = F(max(F(e - kpap_depth(float(p))), F(5.0)))
        return e if float(e) < float(p) else None
    changed, lowered, rec, cmd = run('KPAP and softPAP level 3 together in Mode APAP at 12 hPa', 2, 2, p, {V_SOFT: 0, V_LVL: 2, V_KPAP: 1}, expect=exp_both)
    check('KPAP and softPAP together: record %.3f = pressure %.3f - softPAP %.3f - KPAP %.3f' % (rec[-1], float(p), float(soft_depth(3, p)), float(kpap_depth(float(p)))),
          abs(rec[-1] - max(float(p) - float(soft_depth(3, p)) - float(kpap_depth(float(p))), 5.0)) < 1e-4)

    print('\n%d checks, %s' % (len(results), 'ALL PASSED' if all(results) else '%d FAILED' % results.count(False)))
    sys.exit(0 if all(results) else 1)
