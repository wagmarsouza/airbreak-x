#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit test of the therapy part of the Mode PCV patch, run in Unicorn with the instructions of the image.

    python unit_test_pcv.py <image> <sram snapshot>

The injected routine pcv_wave_step is executed from the image, pass by pass (10 ms), together with the FACTORY
routines it calls: the iVAPS ventilation estimator (0x080A41C0), the iVAPS servo (0x080ABB4C), the filter
initialisers (0x080BF1A0, 0x080BDC42) and the therapy-variable getters. The RAM is a copy of the machine's RAM
taken in the emulator after start-up in Mode PAC, so that the two factory objects are built as on the machine.
Stand-ins, for what needs the running machine:
  variable_get_by_id / variable_set_by_id   a table set by the test (Mode, Mode PCV, Target Vt)
  factory wave step 0x080B03A4              writes EPAP and a marker value (99) as the commanded support; counted
  fvar 0xAE (input of the servo's gain factor; kept on the machine by a module that always runs)
                                            half the absolute flow through a first-order filter
  the patient                               one-compartment lung (compliance, resistance) driven by the commanded
                                            pressure, with an optional inspiratory effort; its flow goes to
                                            fvar 0x25 / 0x26 and its phase to fvar 0x20
Scenarios:
  control    PCV off (Mode PAC without the flag; Mode S and iVAPS with the flag left set): only the factory step runs, RAM untouched
  pure       Target Vt Off: square wave EPAP / IPAP with the times of Ti and Resp. Rate, 70 ms filter, compared
             pass by pass with a model of breath.c; a patient effort does not start breaths
  volume     Target Vt 400 ml: the tidal volume settles on the target; a stiffer lung is compensated
  ceiling    target out of reach: the pressure stays at IPAP; floor: small target: stays at EPAP + 2
  trigger    patient breathing faster than the backup rate: breaths follow the patient, volume per breath is held
  leaving    PCV off again: the borrowed variables are given back
  menu       the two routines of the Mode page (load and store of the option set), with stand-ins for the factory
             load (0x0806A4E6) and store (0x0806AE3A): PCV is shown as option 12 and stored as Mode = PAC + flag;
             the value 12 never reaches the factory store
Exit code 0 only if every expectation holds."""
import math, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *

BASE = 0x08000000
IV, FV = 0x2000E750, 0x2000E948
SP, RET, MODULE = 0x2001F000, 0x08000100, 0x20017000
SLOT = 0x080F9778; FACTORY_WAVE = 0x080B03A4
VAR_GET, VAR_SET = 0x08066FC6, 0x08066E7E
MOP, V_PCV, V_VT = 0x20D, 0x1F5, 0x1F4
MAGIC = 0x9CB50000


class Sim:
    def __init__(self, img, sram):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, img)
        uc.mem_map(0x20000000, 0x20000); uc.mem_write(0x20000000, sram)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.entry = struct.unpack_from('<I', img, SLOT - BASE)[0] & ~1
        self.patched = self.entry != FACTORY_WAVE
        self.vars = {}; self.calls = 0; self.sets = []
        uc.hook_add(UC_HOOK_CODE, self._get, begin=VAR_GET, end=VAR_GET)
        uc.hook_add(UC_HOOK_CODE, self._set, begin=VAR_SET, end=VAR_SET)
        uc.hook_add(UC_HOOK_CODE, self._wave, begin=FACTORY_WAVE, end=FACTORY_WAVE)
        for i in range(0x60, 0x69): self.siv(i, 0)
        for i in (0x18, 0x1B, 0x1C, 0x1D, 0xAC, 0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6): self.sfv(i, 0.0)
        self.siv(0x1B, 2); self.siv(0x76, 0)                     # ramp state as measured in PAC; no "hold" (a patient is breathing)

    def _ret(self, uc): uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
    def _get(self, uc, addr, size, _):
        uc.reg_write(UC_ARM_REG_R0, self.vars.get(uc.reg_read(UC_ARM_REG_R0) & 0xFFFF, 0) & 0xFFFFFFFF); self._ret(uc)
    def _set(self, uc, addr, size, _):
        k, v = uc.reg_read(UC_ARM_REG_R0) & 0xFFFF, uc.reg_read(UC_ARM_REG_R1)
        self.vars[k] = v; self.sets.append((k, v)); self._ret(uc)
    def _wave(self, uc, addr, size, _):
        self.calls += 1
        self.sfv(0x28, self.fv(0x0F)); self.sfv(0x29, 99.0); self._ret(uc)

    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<i', v))
    def iv(self, n): return struct.unpack('<i', self.uc.mem_read(IV + 4 * n, 4))[0]
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', v))
    def fv(self, n): return struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0]
    def ram(self): return bytes(self.uc.mem_read(0x20000000, 0x1E000))

    def step(self):
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, MODULE)
        uc.emu_start(self.entry | 1, RET, count=400000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'pcv_wave_step did not return'


class Lung:
    """One compartment. Pressures in cmH2O, volume in L, flow in L/s."""
    def __init__(self, c=0.04, r=8.0, effort=0.0, effort_period=0, effort_ti=100):
        self.c, self.r, self.v = c, r, None
        self.effort, self.ep, self.eti = effort, effort_period, effort_ti
        self.fast = 0.0
    def step(self, n, p):
        if self.v is None: self.v = self.c * p                    # start in equilibrium
        pmus = 0.0
        if self.ep and (n % self.ep) < self.eti: pmus = self.effort * math.sin(math.pi * (n % self.ep) / self.eti)
        flow = (p + pmus - self.v / self.c) / self.r             # L/s
        self.v += flow * 0.01
        return flow * 60.0                                       # L/min


class RefPure:
    """Model of the two-state timer and filter of pcv_wave_step with Target Vt Off."""
    def __init__(self): self.valid = False
    def step(self, now, ti, period, ipap, epap):
        ti = max(ti, 30); period = max(period, ti + 50)
        if not self.valid: self.valid = True; self.high = 0; self.change = now; self.ps = 0.0
        el = now - self.change
        if self.high:
            if el >= ti: self.high = 0; self.change = now
        elif el >= period - ti: self.high = 1; self.change = now
        f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
        k = f32(0.866)
        self.ps = f32(f32(self.ps * k) + f32((max(ipap - epap, 0.0) if self.high else 0.0) * f32(1.0 - k)))
        return self.ps


def find_set_table(img):
    """The copy of the option-set method table 0x080F567C inside the payload: two zero words, then the factory entries 0 and 1."""
    i = img.find(struct.pack('<4I', 0, 0, 0x0806586F, 0x08065875), 0x3EA10, 0x3F400)
    return None if i < 0 else [struct.unpack_from('<I', img, i + 8 + 4 * k)[0] for k in range(13)]


class Menu:
    """Runs pcv_set_load / pcv_set_commit on a made-up option set object. The factory load copies the stored Mode into the
    'option shown' byte of the accessor (offset 0x15); the factory store writes that byte to Mode and is recorded."""
    SET = 0x2001D800
    def __init__(self, img, sram):
        self.s = Sim(img, sram); self.stored = []
        uc = self.s.uc
        uc.mem_write(self.SET, b'\x00' * 0x2C)
        uc.hook_add(UC_HOOK_CODE, self._load, begin=0x0806A4E6, end=0x0806A4E6)
        uc.hook_add(UC_HOOK_CODE, self._store, begin=0x0806AE3A, end=0x0806AE3A)
    def _load(self, uc, addr, size, _):
        uc.mem_write(uc.reg_read(UC_ARM_REG_R0) + 0x15, bytes([self.s.vars.get(MOP, 0) & 0xFF])); self.s._ret(uc)
    def _store(self, uc, addr, size, _):
        v = bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_R0) + 0x15, 1))[0]
        self.stored.append(v); self.s.vars[MOP] = v; uc.reg_write(UC_ARM_REG_R0, 1); self.s._ret(uc)
    def cur(self): return bytes(self.s.uc.mem_read(self.SET + 4 + 0x15, 1))[0]
    def set_cur(self, v): self.s.uc.mem_write(self.SET + 4 + 0x15, bytes([v]))
    def call(self, fn):
        uc = self.s.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, self.SET)
        uc.emu_start(fn | 1, RET, count=100000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine did not return'


def run(img, sram, seconds, mode=10, pcv=1, vt=0, ipap=16.0, epap=6.0, ti=100, period=400, lung=None, events=None, start=1000):
    s = Sim(img, sram); lung = lung or Lung(); ref = RefPure()
    s.vars = {MOP: mode, V_PCV: pcv, V_VT: vt}
    s.sfv(0x0E, ipap); s.sfv(0x0F, epap); s.sfv(0x07, 4.8); s.siv(5, ti); s.siv(2, period)
    rows = []; worst = 0.0; vae = 0.0; breaths = []; vin = 0.0; was_high = False; p = epap
    for n in range(int(seconds * 100)):
        if events and n in events: events[n](s, lung)
        flow = lung.step(n, p)
        s.sfv(0x25, flow); s.sfv(0x26, flow); s.sfv(0x20, 0.25 if flow > 0 else 0.75)
        vae += (abs(flow) * 0.5 - vae) * 0.02; s.sfv(0xAE, vae)
        s.siv(0, start + n)
        s.step()
        ps = s.fv(0x29); p = s.fv(0x28) + ps
        if s.vars.get(V_PCV) == 1 and s.vars.get(MOP) == 10 and s.vars.get(V_VT, 0) == 0:
            worst = max(worst, abs(ps - ref.step(start + n, ti, period, ipap, epap)))
        high = bool(s.iv(0x64) & 1) if (s.iv(0x64) & 0xFFFF0000) == MAGIC - (1 << 32) or (s.iv(0x64) & 0xFFFFFFFF) >> 16 == MAGIC >> 16 else False
        if high and not was_high: breaths.append([n, 0.0, 0.0])    # [start, inspired ml, peak support]
        if breaths:
            if flow > 0: breaths[-1][1] += flow / 6.0
            breaths[-1][2] = max(breaths[-1][2], ps)
        was_high = high
        rows.append((n, flow, ps, high))
    return s, rows, breaths, worst


def main():
    img = open(sys.argv[1], 'rb').read(); sram = open(sys.argv[2], 'rb').read()[:0x20000]
    name = sys.argv[1].replace('\\', '/').split('/')[-1]
    print(name)
    probe = Sim(img, sram)
    if not probe.patched:
        print('  the step pointer 0x%08X holds the factory routine: image without the patch (nothing to run)' % SLOT); return 0
    print('  pcv_wave_step at 0x%08X' % probe.entry)
    ok = True

    def check(label, cond, detail=''):
        nonlocal ok
        ok &= bool(cond)
        print('  %-66s %s%s' % (label, 'ok' if cond else 'FAIL', ('  ' + detail) if detail else ''))

    # control
    for label, kw in (('Mode PAC, flag 0', dict(mode=10, pcv=0)), ('Mode S, flag left at 1', dict(mode=3, pcv=1)),
                      ('Mode iVAPS, flag left at 1', dict(mode=9, pcv=1)), ('Mode PAC, flag 0, Target Vt 400', dict(mode=10, pcv=0, vt=400))):
        s = Sim(img, sram); s.vars = {MOP: kw['mode'], V_PCV: kw['pcv'], V_VT: kw.get('vt', 0)}
        s.sfv(0x0E, 16.0); s.sfv(0x0F, 6.0); s.siv(5, 100); s.siv(2, 400); s.siv(0, 5000)
        before = s.ram()
        for _ in range(50): s.step()
        after = s.ram()
        diff = [a for a in range(len(before)) if before[a] != after[a] and not (FV + 4 * 0x28 - 0x20000000 <= a < FV + 4 * 0x2A - 0x20000000)]
        check('control, %s: factory step only' % label, s.calls == 50 and not diff and abs(s.fv(0x29) - 99.0) < 1e-6 and not s.sets,
              'factory calls %d, RAM bytes changed outside the two command words %d' % (s.calls, len(diff)))

    # pure PCV (breath.c)
    s, rows, br, worst = run(img, sram, 24.0, vt=0, ipap=16.0, epap=6.0, ti=100, period=400)
    tail = [r for r in rows if r[0] >= 800]
    highs = [r[0] for r in tail if r[3]]
    starts = [b[0] for b in br if b[0] >= 800]
    per = [b - a for a, b in zip(starts, starts[1:])]
    hi_len = len(highs) / max(len(starts) - 0, 1)
    mx = max(r[2] for r in tail); mn = min(r[2] for r in tail)
    check('pure: period 4.00 s, 1.00 s at the high pressure', per and all(x == 400 for x in per) and abs(hi_len - 100) <= 100 / len(starts) + 1, 'periods %s, passes high per breath %.1f' % (sorted(set(per)), hi_len))
    check('pure: support between 0 and IPAP - EPAP = 10.0', abs(mx - 10.0) < 0.01 and abs(mn) < 0.01, 'got %.3f .. %.3f' % (mn, mx))
    b0 = starts[0]; at70 = rows[b0 + 6][2]
    check('pure: 63 % of the step after 70 ms (filter of breath.c)', 5.9 < at70 < 6.7, 'support 70 ms after the change: %.2f' % at70)
    check('pure: every pass equals the model of breath.c', worst < 1e-4, 'max difference %.6f' % worst)
    check('pure: low pressure is the EPAP setting', abs(s.fv(0x28) - 6.0) < 1e-6)
    s, rows, br, _ = run(img, sram, 40.0, vt=0, lung=Lung(effort=6.0, effort_period=300, effort_ti=90))
    n_b = len([b for b in br if b[0] >= 1000])
    check('pure: a patient breathing at 20 / min does not start breaths (15 / min kept)', 7 <= n_b <= 8, '%d breaths in the last 30 s' % n_b)

    # volume loop
    s, rows, br, _ = run(img, sram, 300.0, vt=400, ipap=20.0, epap=5.0, ti=100, period=400, lung=Lung(c=0.04, r=8.0))
    last = [b for b in br if b[0] >= 24000]
    vts = [b[1] for b in last]; mean = sum(vts) / len(vts)
    check('volume, target 400 ml: tidal volume settles on the target', abs(mean - 400) <= 28 and max(vts) - min(vts) <= 30,
          'last minute: mean %.0f ml, %.0f .. %.0f, peak support %.1f, breaths %d' % (mean, min(vts), max(vts), last[-1][2], len(last)))
    first = [b[1] for b in br[1:4]]
    check('volume: starts from EPAP + 2 and climbs', first and first[0] < 200, 'first breaths %s ml' % ['%.0f' % x for x in first])
    ev = {15000: lambda s_, l: setattr(l, 'c', 0.025)}
    s, rows, br, _ = run(img, sram, 400.0, vt=400, ipap=24.0, epap=5.0, lung=Lung(c=0.04, r=8.0), events=ev)
    a = [b for b in br if 13000 <= b[0] < 15000]; z = [b for b in br if b[0] >= 36000]
    ma = sum(b[1] for b in a) / len(a); mz = sum(b[1] for b in z) / len(z)
    check('volume: a stiffer lung (40 -> 25 ml/cmH2O) is compensated', abs(ma - 400) <= 28 and abs(mz - 400) <= 28 and z[-1][2] > a[-1][2] + 2.0,
          'before %.0f ml at %.1f cmH2O, after %.0f ml at %.1f cmH2O' % (ma, a[-1][2], mz, z[-1][2]))
    s, rows, br, _ = run(img, sram, 240.0, vt=900, ipap=13.0, epap=5.0, lung=Lung(c=0.04, r=8.0))
    z = [b for b in br if b[0] >= 18000]
    check('ceiling: target out of reach, support stays at IPAP - EPAP = 8.0', all(abs(b[2] - 8.0) < 0.05 for b in z) and max(b[1] for b in z) < 900,
          'peak support %.2f, tidal volume %.0f ml' % (z[-1][2], z[-1][1]))
    s, rows, br, _ = run(img, sram, 240.0, vt=50, ipap=20.0, epap=5.0, lung=Lung(c=0.06, r=6.0))
    z = [b for b in br if b[0] >= 18000]
    check('floor: small target, support stays at 2.0 above EPAP', all(abs(b[2] - 2.0) < 0.05 for b in z), 'peak support %.2f, tidal volume %.0f ml' % (z[-1][2], z[-1][1]))

    # patient breathing faster than the backup rate
    s, rows, br, _ = run(img, sram, 360.0, vt=400, ipap=22.0, epap=5.0, ti=100, period=400, lung=Lung(c=0.04, r=8.0, effort=4.0, effort_period=300, effort_ti=90))
    z = [b for b in br if b[0] >= 30000]
    rate = len(z) / 60.0 * 60.0 / 60.0
    mz = sum(b[1] for b in z) / len(z)
    check('trigger: breaths follow the patient (20 / min, backup 15 / min)', 19 <= len(z) <= 21, '%d breaths in the last minute' % len(z))
    check('trigger: volume per breath held near the target', abs(mz - 400) <= 40, 'mean %.0f ml at %.1f cmH2O' % (mz, z[-1][2]))

    # leaving PCV
    s, rows, br, _ = run(img, sram, 30.0, vt=400, ipap=20.0, epap=5.0)
    used = (s.iv(0x64) & 0xFFFFFFFF) >> 16 == MAGIC >> 16 and s.fv(0x18) > 0
    s.vars[V_PCV] = 0; s.step()
    clean = all(s.iv(i) == 0 for i in (0x64, 0x65, 0x66, 0x67)) and all(s.fv(i) == 0.0 for i in (0x18, 0x1B, 0x1C, 0xAC, 0xAD, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6))
    check('leaving: PCV off gives the borrowed variables back', used and clean and abs(s.fv(0x29) - 99.0) < 1e-6)
    # the Mode page: load and store of the option set
    tab = find_set_table(img)
    if tab is None:
        print('  (no copy of the option-set table in the image: build with the separate "Mode PCV" row; menu checks skipped)')
    else:
        load, store = tab[2] & ~1, tab[3] & ~1
        def menu(mode, flag, cur=None):
            m = Menu(img, sram); m.s.vars = {MOP: mode, V_PCV: flag, V_VT: 0}
            if cur is not None: m.set_cur(cur)
            return m
        m = menu(10, 1); m.call(load)
        check('menu: load with Mode = PAC and the flag set shows option 12 (PCV)', m.cur() == 12 and not m.s.sets)
        m = menu(10, 0); m.call(load)
        check('menu: load with Mode = PAC without the flag shows option 10 (PAC)', m.cur() == 10 and not m.s.sets)
        m = menu(7, 1); m.call(load)
        check('menu: load with Mode = ASV shows option 7, whatever the flag', m.cur() == 7 and not m.s.sets)
        m = menu(7, 0, cur=12); m.call(store)
        check('menu: storing option 12 from ASV stores Mode = PAC and the flag = 1', m.s.vars[MOP] == 10 and m.s.vars[V_PCV] == 1 and m.stored == [10] and m.cur() == 12,
              'values given to the factory store: %s' % m.stored)
        m = menu(10, 0, cur=12); m.call(store)
        check('menu: storing option 12 from PAC keeps Mode = PAC and sets the flag', m.s.vars[MOP] == 10 and m.s.vars[V_PCV] == 1 and m.stored == [10])
        m = menu(10, 1, cur=10); m.call(store)
        check('menu: storing option 10 (PAC) while in PCV clears the flag', m.s.vars[MOP] == 10 and m.s.vars[V_PCV] == 0 and m.stored == [10])
        m = menu(10, 1, cur=9); m.call(store)
        check('menu: storing option 9 (iVAPS) while in PCV stores iVAPS and clears the flag', m.s.vars[MOP] == 9 and m.s.vars[V_PCV] == 0 and m.stored == [9])
        m = menu(7, 0, cur=3); m.call(store)
        check('menu: storing another mode without PCV touches nothing else', m.s.vars[MOP] == 3 and m.s.sets == [] and m.stored == [3])
        m = menu(12, 0); m.call(load)
        check('menu: a stored Mode = 12 (should never exist) is put right on load', m.s.vars[MOP] == 10 and m.s.vars[V_PCV] == 1 and m.cur() == 12)
    print('RESULT: %s' % ('ALL OK' if ok else 'FAILURES'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
