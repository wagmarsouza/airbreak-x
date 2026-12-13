#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit test of the therapy part of the APAP Lowenstein patch, run in Unicorn with the instructions of the image.

    python unit_test_apaplow.py <image>

The four injected routines (lw_flat_step, lw_snore_step, lw_apnea_step, lw_epr_step) are executed from the image, pass
by pass (10 ms), with these stand-ins for what needs the running machine:
  variable_get_by_id                      answers from a table set by the test (Mode, the three new settings, the
                                          firmware's obstructive-apnea and hypopnea counters)
  the four factory routines they replaced each adds what the scenario says to its own pressure component (a flow-limited
                                          breath, a snoring breath, an apnea response) or, for EPR, writes the relief
                                          term the factory code would write; every call is recorded
A reference model written in Python from the Lowenstein P28 findings (REPORT.md) runs beside it, and the pressure
above the minimum / the relief term are compared on every pass.

Scenarios (pressures in hPa in the comments; the code works in cmH2O, 1 hPa = 1.0197 cmH2O):
  control   Mode AutoSet, CPAP and AutoSet for Her: only the factory routine runs, nothing else is written
  apnea     obstructive apneas every 40 s, Pmin 6, Pmax 16: steps at the 3rd and 4th event, none at the 5th, ...
  hypopnea  the same with hypopneas
  limit     Pmax 20: the apnea-driven rise stops at 13.0
  snore     a snoring breath every 4 s: dyn steps after six breaths, twice per 124 s epoch; std one step per epoch
  flat      a flow-limited breath every 4 s: +0.5 at the end of each epoch (dyn and std in the lowest quarter)
  decay     no events: the first step down after three quiet epochs, then every epoch (upper half of the range) or
            every second epoch (lower half); single flattened breaths do not hold it
  softPAP   sine-like breathing at fixed pressure, levels 1, 2, 3 (stored as option 0, 1, 2), On and Off, and an
            out-of-range stored value
Exit code 0 only if every expectation holds."""
import math
import numpy as np, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET, MODULE = 0x2001F000, 0x08000100, 0x20017000
SLOTS = {'flat': (0x080F8B18, 0x080B7230), 'snore': (0x080F92B0, 0x080B2F88), 'apnea': (0x080F8D58, 0x080B96F4), 'epr': (0x080F886C, 0x080BC080)}
VAR_GET = 0x08066FC6
MOP, V_TYPE, V_SOFT, V_LVL, V_OA, V_HYP = 0x20D, 0x239, 0x23A, 0x23B, 0x121, 0x117
HPA = 1.0197
EPOCH = 12400
T_STRONG = [1.5 * HPA, 1.0 * HPA, 1.0 * HPA, 0.5 * HPA]
T_MILD = [[0.5 * HPA, 0.5 * HPA, 0.2 * HPA, 0.0], [0.5 * HPA, 0.0, 0.0, 0.0]]
T_DOWN = [0.25 * HPA, 0.25 * HPA, 0.5 * HPA, 1.0 * HPA]
T_MED = [1.0 * HPA, 1.0 * HPA, 0.5 * HPA, 0.5 * HPA]
N_FLAT = [5, 4, 4, 3]; N_DOWN = [2, 2, 1, 1]; PEN_MED = 1; SNORE_DELAY = 3; STRONG_WAIT = 18; MED_SNORE = 2
CEILING = 21.0
OA_LIMIT = 13.0 * HPA


def quarter(above, rng):
    rng = max(rng, 0.5 * HPA); pct = above / rng + 0.0005
    return 0 if pct < 0.25 else 1 if pct < 0.50 else 2 if pct < 0.75 else 3


class RefTitration:
    """Python model of lw_titrate() (the law measured on a prisma 20A, 2026-11-22)."""
    def __init__(self): self.valid = False
    def step(self, now, above, flat_breath, snore_breath, oa, hyp, dyn, pmin, pmax):
        epoch = now // EPOCH
        if not self.valid:
            self.valid = True; self.wait = 0; self.clean = 0; self.epoch = epoch; self.oa = oa; self.hyp = hyp; self.last = now
            self.flat = 0; self.snore = 0; self.snore_steps = 0; self.busy = 0; self.started = 0; self.series = 0
            self.need = 0; self.fast = 0; self.arm = 0; self.sfirst = 0
        if ((now ^ self.last) & 0x100) and self.wait: self.wait -= 1    # every 2.56 s
        edge = (now ^ self.last) & 0x80                                 # every 1.28 s
        self.last = now
        sneed = lambda a: 3 if quarter(a, pmax - pmin) == 3 else 4      # quiet epochs after a strong step
        rng = pmax - pmin; room = max(rng, 0.0); oa_room = min(OA_LIMIT - pmin, room)
        above = min(above, room); q = quarter(above, rng)
        if not self.need: self.need = N_DOWN[q]
        if snore_breath and self.snore < 63: self.snore += 1          # counted by lw_snore_step before this pass
        up = lambda a, size, limit: a + max(min(size, limit - a), 0.0)
        for _ in range((oa - self.oa) + (hyp - self.hyp)):
            if self.started and not self.wait:
                above = up(above, T_STRONG[q], max(oa_room, above)); self.wait = STRONG_WAIT; self.arm = 0; q = quarter(above, rng)
                if not self.sfirst: self.need = sneed(above); self.sfirst = 1
            elif not self.busy: self.need = sneed(above)
            self.busy = 1
        self.oa, self.hyp = oa, hyp
        if flat_breath: self.flat = min(self.flat + 1, 63)
        if dyn and self.started and self.snore >= 6 and self.snore_steps < 2 and not self.arm:
            self.arm = SNORE_DELAY; self.snore = 0; self.snore_steps += 1
        elif self.arm and edge:
            self.arm -= 1
            if not self.arm:
                above = up(above, T_STRONG[q], room); self.wait = STRONG_WAIT; self.busy = 1; q = quarter(above, rng)
                if not self.sfirst: self.need = sneed(above); self.sfirst = 1
        if epoch != self.epoch:
            self.epoch = epoch
            if self.started:
                if self.arm:
                    self.arm = 0
                    if not self.busy: self.busy = 1; self.need = N_DOWN[q] + PEN_MED; above = up(above, T_MED[q], room)
                elif self.snore >= 6:
                    if not self.busy:
                        if not dyn: above = up(above, T_STRONG[q], room)
                        self.need = sneed(above)
                    self.busy = 1
                elif not self.busy and self.snore >= MED_SNORE:
                    self.busy = 1; self.need = N_DOWN[q] + PEN_MED; above = up(above, T_MED[q], room)
                elif not self.busy and self.flat >= N_FLAT[q]:
                    self.busy = 1; self.need = N_DOWN[q]; above = up(above, T_MILD[0 if dyn else 1][q], room)
                if self.busy: self.clean = 0; self.series = 0
                else:
                    self.clean += 1
                    if self.clean >= ((1 if self.fast else 2) if self.series else self.need):
                        qd = quarter(above, rng)
                        self.clean = 0; self.series = 1; self.fast = 1 if N_DOWN[qd] == 1 else 0
                        above = max(above - T_DOWN[qd], 0.0)
            self.flat = 0; self.snore = 0; self.snore_steps = 0; self.busy = 0; self.started = 1; self.sfirst = 0
        return above


class RefSoftPap:
    """Python model of lw_softpap() (2026-11-29: the inspiratory increase of level 3 follows the flow; phase 3 = pause after an
    expiration; an inspiration is accepted only with a flow above 0.3 x the peak of the last wave of inspiratory flow)."""
    def __init__(self): self.phase = 0; self.t = 0; self.te = 250; self.noflow = 0; self.dwell = 0; self.xpk = 0; self.qlast = 0; self.xq = 0
    def step(self, level, flow, p, pmax, prev, now=0):
        q64 = float(np.float32(flow) * np.float32(64.0))
        if self.t < 0x1FF: self.t += 1
        self.dwell = min(self.dwell + 1, 15) if flow > 7.0 else 0
        if flow > 1.3:
            q = 0x1FFF if q64 > 8191.0 else int(q64)
            if q > self.xpk: self.xpk = q
        elif flow < -1.3:
            if self.xq: self.qlast = self.xpk
            self.xpk = 0; self.xq = 0
        if self.dwell >= 15: self.xq = 1
        if abs(flow) > 1.3: self.noflow = 0
        elif (now & 3) == 0 and self.noflow < 0x7F: self.noflow += 1
        if self.noflow >= 68 and self.phase != 3: self.phase = 3 if self.phase == 2 else 0
        elif self.dwell >= 15 and q64 > 0.3 * self.qlast and self.phase != 1 and (self.phase != 2 or self.t >= 30):
            if self.phase >= 2:
                e = self.te + int((self.t - self.te) * 3 / 10)        # C division truncates toward zero
                self.te = min(max(e, 35), 400)
            self.phase = 1; self.t = 1
        elif self.phase != 2 and ((flow < -1.3) if self.phase != 1 else (flow < 2.0 and self.t >= 30)):
            if self.phase != 3: self.t = 1
            self.phase = 2
        target = 0.0; up = dn = 0.66 * HPA
        if self.phase == 2:
            band = 0 if p < 8.0 * HPA else 1 if p < 12.0 * HPA else 2
            depth = [[1.0, 1.3, 1.6], [2.0, 2.5, 3.0]][1 if level >= 2 else 0][band] * HPA
            depth = max(min(depth, p - 4.0), 0.0)
            tdrop = int(depth / (0.35 * HPA)) + 1
            if self.t <= tdrop: r = min(max(0.35 * HPA * self.t, -prev), depth)
            elif self.t <= tdrop + 50: r = depth
            else:
                span = max(self.te * 95 // 100 - (tdrop + 50), 16)
                r = max(depth * (1.0 - (self.t - tdrop - 50) / span), 0.0)
            target = -r
        elif self.phase == 1 and level >= 3:
            u = max(min(1.0 * HPA, CEILING - p), 0.0)                 # not limited by the Max Pressure setting
            if flow > 0.0 and self.xpk: target = min(u * q64 / self.xpk, u)
            up = dn = 0.05 * HPA
        d = max(min(target - prev, up), -dn)
        return prev + d


class Sim:
    def __init__(self, img):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, img)
        uc.mem_map(0x20000000, 0x20000)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.entry = {k: struct.unpack_from('<I', img, s - BASE)[0] & ~1 for k, (s, _) in SLOTS.items()}
        self.patched = all(self.entry[k] != f for k, (_, f) in SLOTS.items())
        self.vars = {}; self.calls = {k: 0 for k in SLOTS}; self.effect = {}
        self.by_addr = {f: k for k, (_, f) in SLOTS.items()}
        uc.hook_add(UC_HOOK_CODE, self._get, begin=VAR_GET, end=VAR_GET)
        for k, (_, f) in SLOTS.items(): uc.hook_add(UC_HOOK_CODE, self._factory, begin=f, end=f)

    def _get(self, uc, addr, size, _):
        uc.reg_write(UC_ARM_REG_R0, self.vars.get(uc.reg_read(UC_ARM_REG_R0), 0) & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def _factory(self, uc, addr, size, _):
        k = self.by_addr[addr]; self.calls[k] += 1
        f = self.effect.get(k)
        if f: f(self)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<i', v))
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', v))
    def fv(self, n): return struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0]
    def ram(self): return bytes(self.uc.mem_read(0x20000000, 0x20000))

    def call(self, which):
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, MODULE)
        uc.emu_start(self.entry[which] | 1, RET, count=200000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, which + ' did not return'


def titration_run(img, seconds, dyn, pmin_hpa=6.0, pmax_hpa=16.0, oa_at=(), hyp_at=(), snore_from=None, flat_from=None, start_above=0.0, start_tick=30, snore_at=()):
    """Returns the list of (time s, pressure above the minimum in hPa) at every change, C and reference compared each pass."""
    s = Sim(img); ref = RefTitration()
    pmin, pmax = pmin_hpa * HPA, pmax_hpa * HPA
    s.vars = {MOP: 2, V_TYPE: 0 if dyn else 1, V_SOFT: 1, V_LVL: 0, V_OA: 0, V_HYP: 0}
    s.sfv(0x09, pmax); s.sfv(0x0A, pmin); s.sfv(0xA2, start_above); s.sfv(0xD5, 0.0); s.sfv(0x2B, 0.0); s.siv(0x76, 0)
    oa = hyp = 0; changes = []; last = start_above; worst = 0.0; snore_slots = set(int(x) // 4 for x in snore_at)
    for n in range(int(seconds * 100)):
        now = start_tick + n; t = n / 100.0
        oa += sum(1 for x in oa_at if int(x * 100) == n); hyp += sum(1 for x in hyp_at if int(x * 100) == n)
        breath_end = (n % 400) == 160                                   # a breath ends every 4 s, at 1.6 s + 4 k
        flat_breath = flat_from is not None and t >= flat_from and breath_end
        snore_breath = breath_end and ((snore_from is not None and t >= snore_from) or (int(t) // 4 in snore_slots))
        s.vars[V_OA] = oa; s.vars[V_HYP] = hyp; s.siv(0x00, now)
        s.effect = {'flat': (lambda q: q.sfv(0xA2, q.fv(0xA2) + 0.3)) if flat_breath else (lambda q: q.sfv(0xA2, q.fv(0xA2) * 0.999)),
                    'snore': (lambda q: q.sfv(0xD5, q.fv(0xD5) + 0.4)) if snore_breath else None,
                    'apnea': (lambda q: q.sfv(0x2B, q.fv(0x2B) + 0.7)) if any(int(x * 100) == n for x in oa_at) else None}
        before = s.fv(0xA2)
        s.call('snore'); s.call('apnea'); s.call('flat')
        want = ref.step(now, before, flat_breath, snore_breath, oa, hyp, dyn, pmin, pmax)
        got = s.fv(0xA2)
        worst = max(worst, abs(got - want))
        assert s.fv(0xD5) == 0.0 and s.fv(0x2B) == 0.0, 'factory snore / apnea component not held at 0'
        if abs(got - last) > 1e-4:
            changes.append((round(t, 2), round(got / HPA, 2))); last = got
    return changes, worst, s.calls


def softpap_run(img, level, on, p_hpa, seconds=24.0, bpm=15.0, pmax_hpa=20.0, ti_s=None, pause_s=0.0):
    s = Sim(img); ref = RefSoftPap()
    p = p_hpa * HPA
    s.vars = {MOP: 2, V_TYPE: 1, V_SOFT: 0 if on else 1, V_LVL: level - 1}      # the setting stores option 0, 1, 2 for level 1, 2, 3
    s.sfv(0x2D, p); s.sfv(0x09, pmax_hpa * HPA); s.sfv(0x29, 0.0)
    s.uc.mem_write(MODULE + 0x15, b'\x01')
    s.effect = {'epr': lambda q: q.sfv(0x29, 0.0) if q.uc.mem_read(MODULE + 0x15, 1)[0] == 0 else q.sfv(0x29, -9.0)}
    period = 60.0 / bpm; ti = ti_s or period * 0.4; te = period - ti - pause_s          # pause_s: no flow at the end of the expiration
    s.uc.mem_write(FV + 4 * 0xB2, struct.pack('<I', 0x5A5A5A5A))                          # the second state word starts with garbage
    out = []; worst = 0.0; prev = 0.0
    for n in range(int(seconds * 100)):
        t = (n / 100.0) % period
        flow = 35.0 * math.sin(math.pi * t / ti) if t < ti else -23.0 * math.sin(math.pi * (t - ti) / te) if t < ti + te else 0.0
        s.sfv(0x25, flow); s.siv(0x00, 30 + n)
        s.call('epr')
        got = s.fv(0x29)
        want = ref.step(level, flow, p, pmax_hpa * HPA, prev, 30 + n) if (on and 1 <= level <= 3) else 0.0
        worst = max(worst, abs(got - want)); prev = got
        out.append((n / 100.0, flow, got / HPA))
    return out, worst


def main():
    img = open(sys.argv[1], 'rb').read()
    name = sys.argv[1].replace('\\', '/').split('/')[-1]
    s = Sim(img)
    print(name)
    if not s.patched:
        print('  the four method-table pointers hold the factory routines: image without the patch (nothing to run)')
        return 0
    print('  entry points: ' + '  '.join('%s 0x%08X' % (k, v) for k, v in s.entry.items()))
    ok = True

    def check(label, cond, detail=''):
        nonlocal ok
        ok &= bool(cond)
        print('  %-58s %s%s' % (label, 'ok' if cond else 'FAIL', ('  ' + detail) if detail else ''))

    # control: other modes
    for mode, mname in ((0, 'CPAP'), (1, 'AutoSet'), (11, 'AutoSet for Her'), (7, 'ASV')):
        c = Sim(img); c.vars = {MOP: mode, V_TYPE: 0, V_SOFT: 0, V_LVL: 3, V_OA: 5, V_HYP: 5}
        for i, v in ((0xA2, 1.25), (0xD5, 0.5), (0x2B, 0.75), (0x29, -1.5), (0x2D, 10.0), (0x25, -20.0), (0x09, 20.0), (0x0A, 4.0)): c.sfv(i, v)
        c.siv(0, 5000); c.uc.mem_write(MODULE + 0x15, b'\x01')
        before = c.ram()
        for k in SLOTS: c.call(k)
        after = c.ram()
        diff = [a for a in range(0, 0x1E000) if before[a] != after[a]]            # the stack page is above 0x2001E000
        check('control, Mode %s: factory routines only, no RAM written' % mname, c.calls == {k: 1 for k in SLOTS} and not diff, 'calls %s, bytes changed %d' % (c.calls, len(diff)))

    ev = [80 + 40 * k for k in range(8)]                                           # events end at 80, 120, ... 360 s
    exp = [(160.0, 1.5), (240.0, 3.0), (320.0, 4.0)]
    for label, kw in (('apnea every 40 s, dyn', dict(dyn=True, oa_at=ev)), ('apnea every 40 s, std', dict(dyn=False, oa_at=ev)),
                      ('hypopnea every 40 s, dyn', dict(dyn=True, hyp_at=ev))):
        ch, worst, calls = titration_run(img, 400, **kw)
        check('%s: +1.5, 40 s later nothing (46 s wait), +1.5, nothing, +1.0' % label, ch == exp and worst < 2e-3, '%s (max diff to the model %.5f)' % (ch, worst))
    ch, worst, _ = titration_run(img, 1100, dyn=True, pmax_hpa=20.0, oa_at=[80 + 80 * k for k in range(12)])
    check('apnea every 80 s, Pmax 20: every one answered, rise stops at 13.0 (7.0 above Pmin 6)', ch and max(c[1] for c in ch) == 7.0 and [c[1] for c in ch][:6] == [1.5, 3.0, 4.5, 5.5, 6.5, 7.0] and worst < 2e-3, str(ch))
    ch, worst, _ = titration_run(img, 900, dyn=True, oa_at=[130])
    check('one apnea at 130 s: +1.5 at once, first step down after FOUR quiet epochs', [(round(c[0]), c[1]) for c in ch[:2]] == [(130, 1.5), (744, 1.25)] and worst < 2e-3, '%s (max diff %.5f)' % (ch, worst))
    for dyn in (True, False):
        ch, worst, _ = titration_run(img, 640, dyn=dyn, snore_at=[130, 134, 138])
        check('three snoring breaths in an epoch, %s: medium step +1.0 at its end, step down after THREE quiet epochs (2 of the lowest quarter + 1)' % ('dyn' if dyn else 'std'),
              [(round(c[0]), c[1]) for c in ch[:2]] == [(248, 1.0), (620, 0.75)] and worst < 2e-3, '%s (max diff %.5f)' % (ch, worst))
    ch, worst, _ = titration_run(img, 400, dyn=True, snore_at=[130])
    check('a single snoring breath in an epoch: no step', ch == [] and worst < 2e-3, str(ch))
    ch, worst, _ = titration_run(img, 410, dyn=True, snore_from=60)
    check('snore, dyn: six breaths, twice per epoch', [c[1] for c in ch] == [1.5, 3.0, 4.0, 5.0, 6.0] and worst < 2e-3, str(ch))
    ch, worst, _ = titration_run(img, 360, dyn=False, snore_from=60)
    check('snore, std: one step at the end of the epoch', [c[1] for c in ch] == [1.5] and worst < 2e-3, str(ch))
    ch, worst, _ = titration_run(img, 520, dyn=True, flat_from=60)
    check('flattening, dyn: +0.5 at the end of each epoch', [c[1] for c in ch] == [0.5, 1.0, 1.5] and worst < 2e-3, str(ch))
    ch, worst, _ = titration_run(img, 520, dyn=False, flat_from=60)
    check('flattening, std: +0.5 at the end of each epoch (lowest quarter)', [c[1] for c in ch] == [0.5, 1.0, 1.5] and worst < 2e-3, str(ch))
    ch, worst, _ = titration_run(img, 900, dyn=True, flat_from=60, pmin_hpa=6.0, pmax_hpa=8.0)
    check('flattening, dyn, range 2: +0.5 +0.5 +0.2 +0.2 +0.2 then none', [c[1] for c in ch] == [0.5, 1.0, 1.2, 1.4, 1.6] and worst < 2e-3, '%s (max diff %.5f)' % (ch, worst))
    ch, worst, _ = titration_run(img, 900, dyn=False, flat_from=60, pmin_hpa=6.0, pmax_hpa=8.0)
    check('flattening, std, range 2: +0.5 then none', [c[1] for c in ch] == [0.5] and worst < 2e-3, '%s (max diff %.5f)' % (ch, worst))
    ch, worst, _ = titration_run(img, 1100, dyn=True, start_above=5.0 * HPA)
    check('no events from 11.0 (third quarter): -0.5 after one quiet epoch, -0.25 one epoch later (the step before started in the upper half), then every second epoch',
          [c[1] for c in ch][:4] == [4.5, 4.25, 4.0, 3.75] and [round(c[0]) for c in ch][:4] == [248, 372, 620, 868] and worst < 2e-3, '%s (max diff %.5f)' % (ch, worst))
    ch, worst, _ = titration_run(img, 760, dyn=True, start_above=8.0 * HPA)
    check('no events from 14.0 (upper half): -1.0 after one quiet epoch, then a step every epoch', [c[1] for c in ch][:3] == [7.0, 6.5, 6.0] and
          [round(c[0]) for c in ch][:3] == [248, 372, 496] and worst < 2e-3, '%s (max diff %.5f)' % (ch, worst))
    # hold: the factory code keeps the pressure at the minimum
    c = Sim(img); c.vars = {MOP: 2, V_TYPE: 0, V_OA: 0, V_HYP: 0}; c.sfv(0x09, 16.0); c.sfv(0x0A, 6.0); c.sfv(0xA2, 0.0); c.siv(0x76, 1); c.siv(0, 100)
    c.call('flat')
    check('hold (factory keeps the minimum): component left at 0', c.fv(0xA2) == 0.0)

    for level, on, p, lo, hi in ((1, True, 6.0, -1.0, 0.0), (2, True, 6.0, -2.0, 0.0), (1, True, 10.0, -1.3, 0.0), (2, True, 10.0, -2.5, 0.0),
                                 (1, True, 16.0, -1.6, 0.0), (2, True, 16.0, -3.0, 0.0), (3, True, 6.0, -2.0, 1.0), (3, True, 10.0, -2.5, 1.0),
                                 (3, True, 16.0, -3.0, 1.0), (2, True, 4.5, -(4.5 * HPA - 4.0) / HPA, 0.0), (4, True, 10.0, 0.0, 0.0), (2, False, 10.0, 0.0, 0.0),
                                 (3, False, 10.0, 0.0, 0.0)):
        out, worst = softpap_run(img, level, on, p)
        tail = [r for (t, f, r) in out if t >= 8.0]
        mn, mx = min(tail), max(tail)
        check('softPAP %s level %d at %.1f: %.2f .. %+.2f' % ('On' if on else 'Off', level, p, lo, hi),
              abs(mn - lo) < 0.01 and abs(mx - hi) < 0.01 and worst < 2e-3, 'got %.3f .. %+.3f, max diff to the model %.5f' % (mn, mx, worst))
    out, _ = softpap_run(img, 2, True, 10.0)
    insp = [r for (t, f, r) in out if t >= 8.0 and f > 15.0]
    check('softPAP level 2: no change while inspiratory flow is high', max(abs(x) for x in insp) < 1e-6)
    # level 3: the increase is not limited by the Max Pressure setting, only by the highest pressure of the mode
    out, worst = softpap_run(img, 3, True, 10.0, pmax_hpa=10.0)
    check('softPAP level 3 at 10.0 with Max Pressure 10.0: still +1.00', abs(max(r for (t, f, r) in out if t >= 8.0) - 1.0) < 0.01 and worst < 2e-3)
    out, worst = softpap_run(img, 3, True, 19.2)
    check('softPAP level 3 at 19.2: full increase, +1.00 (the limit is now 21 cmH2O)', abs(max(r for (t, f, r) in out if t >= 8.0) - 1.0) < 0.01 and worst < 2e-3)
    out, worst = softpap_run(img, 3, True, 20.0 / HPA)
    room = (CEILING - 20.0) / HPA
    check('softPAP level 3 at 20.0 cmH2O: increase held to the room below 21 cmH2O (%+.2f hPa)' % room, abs(max(r for (t, f, r) in out if t >= 8.0) - room) < 0.01 and worst < 2e-3)
    # level 3, shape of the inspiration: the increase FOLLOWS THE FLOW of the breath (no hold time)
    out, worst = softpap_run(img, 3, True, 10.0)
    cyc = [(round(t - 8.0, 2), f, r) for (t, f, r) in out if 8.0 <= t < 12.0]
    t_in = next(c[0] for c in cyc if c[1] > 7.0) + 0.14              # inspiration is taken 15 passes after the flow passes 7 L/min
    pk = max(cyc, key=lambda c: c[1]); late = next(c for c in cyc if c[0] > pk[0] and 0.0 < c[1] <= 0.5 * pk[1])
    check('softPAP level 3 shape (inspiration 1.6 s): taken %.2f s after the flow starts ; +1.0 at the peak of the flow ; half of it when the flow has fallen to half' % t_in,
          0.20 <= t_in <= 0.30 and abs(pk[2] - 1.0) < 0.02 and abs(late[2] - late[1] / pk[1]) < 0.06 and worst < 2e-3,
          'at the peak %+.2f ; with the flow at %.0f %% of the peak %+.2f' % (pk[2], 100.0 * late[1] / pk[1], late[2]))
    t_ex = next(c[0] for c in cyc if c[0] > t_in + 0.5 and c[1] < 2.0)
    check('softPAP: expiration is taken when the flow falls below +2 L/min, before it crosses zero', next(c[1] for c in cyc if c[0] >= t_ex) > 0.0 and
          min(c[2] for c in cyc if t_ex <= c[0] <= t_ex + 0.3) < -2.0, 'flow at that pass %+.1f L/min ; relief 0.3 s later %+.2f hPa' % (
              next(c[1] for c in cyc if c[0] >= t_ex), min(c[2] for c in cyc if t_ex <= c[0] <= t_ex + 0.3)))
    # a long inspiration (3.2 s, 8 breaths a minute): the support stays with the breath (it used to start down 0.8 s after the start)
    out, worst = softpap_run(img, 3, True, 10.0, seconds=45.0, bpm=8.0, ti_s=3.2)
    cyc = [(round(t - 30.0, 2), f, r) for (t, f, r) in out if 30.0 <= t < 37.5]
    t_in = next(c[0] for c in cyc if c[1] > 7.0) + 0.14
    at = lambda x: min(cyc, key=lambda c: abs(c[0] - t_in - x))[2]
    check('softPAP level 3, inspiration of 3.2 s: the support is still there 1.4 s and 2.0 s into it (%+.2f, %+.2f) and is gone only when the flow is' % (at(1.4), at(2.0)),
          at(1.4) > 0.9 and at(2.0) > 0.7 and worst < 2e-3 and min(c[2] for c in cyc if c[1] > 10.0 and c[0] > t_in + 0.4) > 0.25, 'max diff to the model %.5f' % worst)
    # an expiration that ends in a pause without flow (3 s): its whole length is learned, so the return of the relief gets slower, not faster
    out, worst = softpap_run(img, 2, True, 13.0, seconds=70.0, bpm=8.0, ti_s=1.8, pause_s=3.0)
    cyc = [(round(t - 60.0, 2), f, r) for (t, f, r) in out if 60.0 <= t < 67.5]
    t_ex = next(c[0] for c in cyc if c[0] > 1.0 and c[1] < 2.0); back = next(c[0] for c in cyc if c[0] > t_ex + 0.8 and c[2] > -0.05)
    check('softPAP level 2, expirations that end in a 3 s pause: the relief is given back over %.1f s (the learned expiration is the whole 5.7 s, limited to 4 s)' % (back - t_ex),
          3.4 <= back - t_ex <= 3.9 and worst < 2e-3, 'max diff to the model %.5f' % worst)
    print('RESULT: %s' % ('ALL OK' if ok else 'FAILURES'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
