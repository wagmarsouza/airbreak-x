# -*- coding: utf-8 -*-
"""Unit test of the HFT flow servo (hft_cpap_step) with Unicorn: the routine is run from the image, pass by pass, against a model of the
circuit, and compared with a reference model of the routine itself.

    python unit_test_hft.py <image with the HFT package>

Stubs: variable_get_by_id (0x08066FC6) answers from a table; the factory CPAP pass routine (0x080A1C0E) is replaced by what it does
(float variable 0x28 = float variable 0x06). Model of the factory ramp, run after every pass on the therapy pressure (float variable
0x2D): 'follow' moves it towards the target (0x28) at 1 cmH2O/s; 'stuck' only ever lowers it (what the factory code does while it sees no
breathing). Circuit model (an ASSUMPTION, not a measurement): the pressure at the outlet follows the therapy pressure at no more than
5 cmH2O/s, and the flow through tube and cannula is sqrt(pressure / k) L/min; k = 0.0125 gives 40 L/min at 20 cmH2O.
Checks: the controls (mode without the mark; mark with another mode), convergence for several settings and cannulas, blocked cannula, open
circuit, change of the setting, restart after a pause, breathing disturbance, bad state, and the limits in every run."""
import math, struct, sys
import numpy as np
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC

BASE = 0x08000000; IV = 0x2000E750; FV = IV + 4 * 0x7E; SP = 0x2001F000; RET = 0x20000F00; MODULE = 0x20001000
VAR_GET = 0x08066FC6; SLOT_CPAP = 0x080F88D8; FACTORY_CPAP = 0x080A1C0E
SLOT_TIMER = 0x080F9DCC; FACTORY_TIMER = 0x080EBF3A; ALERT_RAISE = 0x0806A3F8
VAR_MODE, VAR_HFT = 0x020D, 0x009B
F = np.float32
P_FLOOR, P_CEILING, KI, RATE, TAU, GAP, MAGIC, HFT_ON = F(2.0), F(25.0), F(0.15), F(0.5), F(100.0), 50, 0x48, 100
BLOCK_FLOW, BLOCK_TICKS = F(0.5), 16
ok = True


def check(name, cond, detail=''):
    global ok
    ok = ok and bool(cond)
    print('%-4s %s%s' % ('ok' if cond else 'FAIL', name, ('  [%s]' % detail) if detail else ''))


class Sim:
    def __init__(self, img):
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.mem_map(BASE, 0x100000); uc.mem_write(BASE, img); uc.mem_map(0x20000000, 0x20000)
        uc.reg_write(UC_ARM_REG_C1_C0_2, 0x00F00000); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
        self.entry = struct.unpack_from('<I', img, SLOT_CPAP - BASE)[0] & ~1
        self.vars = {}; self.factory_calls = 0; self.alerts = []; self.pass_no = 0
        uc.hook_add(UC_HOOK_CODE, self._get, begin=VAR_GET, end=VAR_GET)
        uc.hook_add(UC_HOOK_CODE, self._alert, begin=ALERT_RAISE, end=ALERT_RAISE)
        uc.hook_add(UC_HOOK_CODE, self._factory, begin=FACTORY_CPAP, end=FACTORY_CPAP)

    def _get(self, uc, addr, size, _):
        uc.reg_write(UC_ARM_REG_R0, self.vars.get(uc.reg_read(UC_ARM_REG_R0) & 0xFFFF, 0) & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def _alert(self, uc, addr, size, _):
        self.alerts.append((self.pass_no, uc.reg_read(UC_ARM_REG_R0)))
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def _factory(self, uc, addr, size, _):
        self.factory_calls += 1
        self.sfv(0x28, self.fv(0x06))
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)

    def siv(self, n, v): self.uc.mem_write(IV + 4 * n, struct.pack('<I', v & 0xFFFFFFFF))
    def iv(self, n): return struct.unpack('<I', self.uc.mem_read(IV + 4 * n, 4))[0]
    def sfv(self, n, v): self.uc.mem_write(FV + 4 * n, struct.pack('<f', float(v)))
    def fv(self, n): return struct.unpack('<f', self.uc.mem_read(FV + 4 * n, 4))[0]
    def raw(self, n, b): self.uc.mem_write(FV + 4 * n, b)
    def words(self): return bytes(self.uc.mem_read(IV, 0x800))

    def step(self):
        uc = self.uc
        uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, MODULE)
        uc.emu_start(self.entry | 1, RET, count=20000)
        assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'routine did not return'


class Ref:
    """reference model of hft_cpap_step (single precision, the same order of operations)"""
    def __init__(self): self.valid = False; self.p = F(0); self.filt = F(0); self.last = 0; self.blocked = 0; self.alerts = 0
    def step(self, now, setting, flow):
        now &= 0xFFFF
        flow = F(flow)
        if not (flow > 0): flow = F(0)
        if flow > 300: flow = F(300)
        dt = (now - self.last) & 0xFFFF
        if not self.valid or dt > GAP or not (self.p >= P_FLOOR) or not (self.p <= P_CEILING) or not (self.filt >= 0) or not (self.filt <= 300):
            self.p = P_FLOOR; self.filt = flow; dt = 0; self.valid = True; self.blocked = 0
        if dt:
            a = F(dt) / TAU
            if a > 1: a = F(1)
            self.filt = F(self.filt + F(F(flow - self.filt) * a))
            step = F(F(F(KI * F(F(setting) - self.filt)) * F(dt)) * F(0.01)); limit = F(F(RATE * F(dt)) * F(0.01))
            if step > limit: step = limit
            if step < -limit: step = -limit
            self.p = F(self.p + step)
            if self.p < P_FLOOR: self.p = P_FLOOR
            if self.p > P_CEILING: self.p = P_CEILING
            if not (self.p >= F(P_CEILING - F(0.05)) and self.filt < F(BLOCK_FLOW * F(setting))): self.blocked = 0
            elif (now ^ self.last) & 0x80:
                self.blocked += 1
                if self.blocked >= BLOCK_TICKS: self.blocked = 0; self.alerts += 1
        self.last = now
        return self.p


def run(img, seconds, setting, k=0.0125, flow_fn=None, mode=0, stored=None, change=None, pause=None, breath=0.0, start_tick=1000, poison=None, ramp='follow'):
    """-> dict(t, p, target, flow lists ; worst difference to the reference ; factory calls)"""
    s = Sim(img); ref = Ref()
    s.vars = {VAR_MODE: mode, VAR_HFT: (HFT_ON + setting) if stored is None else stored}
    s.sfv(0x06, 8.0)
    p_act = 4.0; s.sfv(0x2D, 4.0); out = dict(t=[], p=[], target=[], flow=[], base=[]); worst = 0.0; tick = start_tick; touched = 0
    before = None
    for n in range(int(seconds * 100)):
        t = n / 100.0
        if change and abs(t - change[0]) < 0.005: s.vars[VAR_HFT] = HFT_ON + change[1]; setting = change[1]
        if pause and abs(t - pause[0]) < 0.005: tick += pause[1]                      # the routine is not called for a while
        if poison and n == poison: s.raw(0x21, struct.pack('<I', 0x7FC00000))         # not a number in the state
        flow = flow_fn(t, p_act) if flow_fn else math.sqrt(max(p_act, 0.0) / k)
        flow += breath * math.sin(2 * math.pi * t / 4.0)
        s.sfv(0x03, flow); s.siv(0x00, tick); s.pass_no = n
        if before is None: before = s.words()
        b0 = bytes(s.uc.mem_read(FV + 4 * 0x2D, 4))
        s.step()
        touched += bytes(s.uc.mem_read(FV + 4 * 0x2D, 4)) != b0
        target = s.fv(0x28); base = s.fv(0x2D)
        if s.vars[VAR_HFT] >= HFT_ON and mode == 0:
            if poison and n == poison: ref.p = F('nan')
            want = ref.step(tick, setting, flow)
            worst = max(worst, abs(float(target) - float(want)), abs(s.fv(0x21) - float(want)), abs(base - float(want)))
        d = target - base                                                              # the factory ramp, on the therapy pressure
        base += max(-0.01, min(0.01 if ramp == 'follow' else 0.0, d))
        s.sfv(0x2D, base)
        p_act += max(-0.05, min(0.05, base - p_act))                                   # the blower
        out['t'].append(t); out['p'].append(p_act); out['target'].append(target); out['flow'].append(flow); out['base'].append(base)
        tick += 1
    out['worst'] = worst; out['calls'] = s.factory_calls; out['alerts'] = s.alerts; out['ref_alerts'] = ref.alerts; out['touched'] = touched; out['changed'] = sum(1 for a, b in zip(before, s.words()) if a != b); out['sim'] = s
    return out


def timer_call(img, stored, mode, limit):
    """calls the timer method through its table entry; the factory method is replaced by a recorder -> (limit it received, timer it received, value returned)"""
    s = Sim(img); s.vars = {VAR_MODE: mode, VAR_HFT: stored}; seen = {}
    def fac(uc, addr, size, _):
        seen['timer'] = uc.reg_read(UC_ARM_REG_R0); seen['limit'] = uc.reg_read(UC_ARM_REG_R0 + 1)
        uc.reg_write(UC_ARM_REG_R0, 0x5A); uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR) | 1)
    s.uc.hook_add(UC_HOOK_CODE, fac, begin=FACTORY_TIMER, end=FACTORY_TIMER)
    entry = struct.unpack_from('<I', img, SLOT_TIMER - BASE)[0] & ~1
    uc = s.uc
    uc.reg_write(UC_ARM_REG_SP, SP); uc.reg_write(UC_ARM_REG_LR, RET | 1); uc.reg_write(UC_ARM_REG_R0, 0x20002340); uc.reg_write(UC_ARM_REG_R0 + 1, limit)
    uc.emu_start(entry | 1, RET, count=20000)
    assert uc.reg_read(UC_ARM_REG_PC) & ~1 == RET, 'timer method did not return'
    return seen.get('limit'), seen.get('timer'), uc.reg_read(UC_ARM_REG_R0)


def main():
    img = open(sys.argv[1], 'rb').read()
    print('image: %d bytes, pass routine of the CPAP module at 0x%08X' % (len(img), struct.unpack_from('<I', img, SLOT_CPAP - BASE)[0] & ~1))
    check('the pointer at 0x080F88D8 is not the factory routine', (struct.unpack_from('<I', img, SLOT_CPAP - BASE)[0] & ~1) != FACTORY_CPAP)
    lim = lambda o: min(o['target']) >= 2.0 - 1e-6 and max(o['target']) <= 25.0 + 1e-6
    # ---- controls
    o = run(img, 5, 25, stored=25)
    check('control, Mode CPAP without the mark (stored 25): target = Set Pressure on every pass, state untouched',
          all(abs(x - 8.0) < 1e-6 for x in o['target']) and o['calls'] == 500 and o['sim'].iv(0x08) == 0 and o['sim'].iv(0x41) == 0 and o['sim'].fv(0x21) == 0.0
          and o['touched'] == 0 and abs(o['base'][-1] - 8.0) < 0.02, 'factory calls %d ; passes in which the routine changed the therapy pressure: %d' % (o['calls'], o['touched']))
    o = run(img, 5, 25, stored=6)
    check('control, Mode CPAP with the old value of the variable (6): target = Set Pressure, therapy pressure untouched', all(abs(x - 8.0) < 1e-6 for x in o['target']) and o['sim'].iv(0x08) == 0 and o['touched'] == 0)
    o = run(img, 5, 25, mode=1)
    check('control, mark set but Mode AutoSet: target = what the factory left, state and therapy pressure untouched', all(abs(x - 8.0) < 1e-6 for x in o['target']) and o['sim'].iv(0x08) == 0 and o['touched'] == 0)
    # ---- convergence
    for setting, k in ((25, 0.0125), (40, 0.0125), (15, 0.0125), (25, 0.03), (25, 0.005), (40, 0.005)):
        o = run(img, 120, setting, k=k)
        fl = o['flow'][-500:]; need = k * setting * setting; reach = min(max(need, 2.0), 25.0); want_flow = math.sqrt(reach / k)
        t_in = next((t for t, f in zip(o['t'], o['flow']) if abs(f - want_flow) < 1.0), None)
        check('Flow %d, k %.4f (needs %.1f cmH2O): flow %.1f L/min at %.1f cmH2O, within 1 L/min after %s s, highest flow after the first 3 s %.1f, code = model' % (
              setting, k, need, sum(fl) / len(fl), o['p'][-1], '%.0f' % t_in if t_in is not None else 'never', max(o['flow'][300:])),
              abs(sum(fl) / len(fl) - want_flow) < 0.5 and max(fl) - min(fl) < 0.5 and max(o['flow'][300:]) < want_flow * 1.10 + 1.0 and o['worst'] < 2e-4 and lim(o),
              'max diff to the model %.6f' % o['worst'])
    o = run(img, 60, 15, k=0.005)
    check('Flow 15 with a wide cannula (k 0.005, needs 1.1 cmH2O): the target stays at the floor 2.0 and the flow is %.1f L/min (the floor does not let it go lower)' % o['flow'][-1],
          abs(o['target'][-1] - 2.0) < 1e-6 and max(o['target']) < 2.0 + 1e-6 and o['worst'] < 2e-4)
    o = run(img, 120, 15, stored=HFT_ON + 4)
    check('stored value below the lowest flow (100 + 4): served as 15 L/min (flow %.1f)' % o['flow'][-1], abs(o['flow'][-1] - 15.0) < 0.5 and o['worst'] < 2e-4)
    # ---- faults
    o = run(img, 120, 25, flow_fn=lambda t, p: 0.0)
    t_top = next(t for t, x in zip(o['t'], o['target']) if x >= 25.0 - 1e-6)
    rate = max(b - a for a, b in zip(o['target'], o['target'][1:])) * 100
    al = o['alerts']
    check('blocked cannula (no flow): the target rises %.2f cmH2O/s, reaches 25.0 at %.0f s and stays' % (rate, t_top),
          abs(rate - 0.5) < 0.01 and 44 < t_top < 48 and abs(o['target'][-1] - 25.0) < 1e-6 and lim(o) and o['worst'] < 2e-4)
    check('blocked cannula: the factory alert routine is called with 1 ("Tubing blocked") %.1f s after the ceiling is reached, and again every %.1f s while it lasts (the model agrees: %d)' % (
          al[0][0] / 100.0 - t_top if al else -1, (al[1][0] - al[0][0]) / 100.0 if len(al) > 1 else -1, o['ref_alerts']),
          len(al) >= 2 and all(a[1] == 1 for a in al) and 18.5 < al[0][0] / 100.0 - t_top < 22.5 and abs((al[1][0] - al[0][0]) / 100.0 - 20.48) < 0.02 and len(al) == o['ref_alerts'], str(al[:3]))
    o = run(img, 150, 40, k=0.05)
    check('very narrow cannula (Flow 40 would need 80 cmH2O): the target stays at 25.0 with %.1f L/min, more than half the setting: no alert' % o['flow'][-1],
          abs(o['target'][-1] - 25.0) < 1e-6 and o['flow'][-1] > 20.0 and not o['alerts'] and o['worst'] < 2e-4)
    o = run(img, 60, 25, ramp='stuck')
    check('factory ramp that never raises the therapy pressure (what it does with no breathing detected): the servo writes the therapy pressure itself, %.1f L/min at %.1f cmH2O' % (o['flow'][-1], o['base'][-1]),
          abs(o['flow'][-1] - 25.0) < 1.0 and abs(o['base'][-1] - 7.8) < 0.3 and o['worst'] < 2e-4)
    o = run(img, 120, 25, flow_fn=lambda t, p: 0.0, ramp='stuck')
    check('the same factory ramp with the cannula blocked: therapy pressure %.1f cmH2O at the end, alert raised' % o['base'][-1], abs(o['base'][-1] - 25.0) < 1e-6 and len(o['alerts']) >= 2)
    o = run(img, 60, 25, flow_fn=lambda t, p: 150.0)
    check('open circuit (150 L/min whatever the pressure): the target stays at the floor', max(o['target']) < 2.0 + 1e-6 and o['worst'] < 2e-4)
    o = run(img, 60, 25, flow_fn=lambda t, p: (0.0 if t < 30 else math.sqrt(max(p, 0) / 0.0125)))
    check('cannula blocked for 30 s then free: back to 25 L/min (%.1f) without leaving the limits, highest flow %.1f' % (o['flow'][-1], max(o['flow'][3000:])),
          abs(o['flow'][-1] - 25.0) < 1.0 and lim(o) and o['worst'] < 2e-4)
    # ---- setting, restart, disturbance, bad state
    o = run(img, 150, 20, change=(60.0, 35))
    check('setting 20 -> 35 at 60 s: flow %.1f before and %.1f after' % (o['flow'][5900], o['flow'][-1]), abs(o['flow'][5900] - 20) < 0.5 and abs(o['flow'][-1] - 35) < 0.5 and o['worst'] < 2e-4)
    o = run(img, 80, 25, pause=(40.0, 200))
    check('pause of 2 s in the calls at 40 s: the servo starts again at the floor (target %.2f right after)' % o['target'][4000],
          abs(o['target'][4000] - 2.0) < 1e-6 and abs(o['base'][4000] - 2.0) < 1e-6 and abs(o['flow'][-1] - 25) < 1.0 and o['worst'] < 2e-4)
    o = run(img, 120, 25, breath=3.0)
    rip = max(o['target'][-800:]) - min(o['target'][-800:])
    check('breathing adds +-3 L/min at 15 a minute: mean flow %.1f, ripple of the target %.2f cmH2O' % (sum(o['flow'][-800:]) / 800, rip),
          abs(sum(o['flow'][-800:]) / 800 - 25) < 0.5 and rip < 0.6 and o['worst'] < 2e-4)
    o = run(img, 30, 25, poison=1500)
    check('state made "not a number" at 15 s: the servo starts again at the floor (target %.2f on that pass), never outside the limits' % o['target'][1500],
          abs(o['target'][1500] - 2.0) < 1e-6 and lim(o) and all(x == x for x in o['target']) and o['worst'] < 2e-4)
    o = run(img, 20, 25, start_tick=0xFFFFF000)
    check('pass counter wrapping around: no restart, code = model', min(o['target'][100:]) > 2.0 and o['worst'] < 2e-4, 'max diff %.6f' % o['worst'])
    quiet = [run(img, 120, s_, k=k_) for s_, k_ in ((25, 0.0125), (40, 0.0125), (15, 0.005))] + [run(img, 60, 25, flow_fn=lambda t, p: 150.0), run(img, 60, 25, stored=25), run(img, 60, 25, mode=1)]
    check('no alert in the normal runs, at the floor, with the circuit open, without the mark or in Mode AutoSet', all(not o_['alerts'] for o_ in quiet))
    # ---- drying: the cool-down limit of the humidifier state machine
    check('the pointer at 0x080F9DCC is not the factory method', (struct.unpack_from('<I', img, SLOT_TIMER - BASE)[0] & ~1) != FACTORY_TIMER)
    r = timer_call(img, HFT_ON + 25, 0, 1800000)
    check('drying, HFT: the cool-down limit 1,800,000 ms is asked as 5,400,000 ms (90 min); same timer, answer passed on', r == (5400000, 0x20002340, 0x5A), str(r))
    r = [timer_call(img, HFT_ON + 25, 0, x)[0] for x in (600000, 1200000, 1799999, 1800001, 0)]
    check('drying, HFT: every other limit is passed unchanged (warm-up 1,200,000, ready 600,000, ...)', r == [600000, 1200000, 1799999, 1800001, 0], str(r))
    r = [timer_call(img, st, md, 1800000) for st, md in ((25, 0), (6, 0), (HFT_ON + 25, 1), (HFT_ON + 25, 7), (HFT_ON + 25, 9))]
    check('drying, controls (CPAP without the mark, old value, mark with Mode AutoSet / ASV / iVAPS): the limit stays 1,800,000 ms',
          all(x == (1800000, 0x20002340, 0x5A) for x in r), str([x[0] for x in r]))
    print('RESULT: %s' % ('ALL OK' if ok else 'FAILURES'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
