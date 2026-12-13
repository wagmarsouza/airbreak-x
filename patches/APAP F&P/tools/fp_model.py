# -*- coding: utf-8 -*-
"""Reference model of the Mode APAP F&P patch: what the injected code has to do, pass by pass. One pass = 100 ms (the cadence
of the AutoSet response modules). It uses the SAME arithmetic as the payload (src/apapfp.c): integers for the whole state, and
single-precision floats (numpy.float32) where the payload uses floats, so the unit test can compare the two exactly.

Inputs of one pass (dict):
   now      pass counter of the therapy loop, 10 ms per count (integer variable 0x00)
   flow     patient flow, L/min, inspiration positive (float variable 0x25)
   fl       the factory flattening component rose in this pass (a flow-limited breath, ResMed detector)
   oa, hyp  counters of obstructive apneas (CAC 0x0121) and of hypopneas (HYC 0x0117)
   hold     integer variable 0x76: settling time at the start of therapy, the factory holds the minimum pressure
   pmin, pmax, pstart   Min Pressure, Max Pressure, Start Pressure (float variables 0x0A, 0x09, 0x05)
   ramp     Ramp Time is on (integer variable 0x03 >= 1)
   sa_on    SensAwake setting (variable 0x0099): 1 = On
   kind     (optional) 'own' = APAP F&P, the default; 'guest' = another automatic mode (AutoSet, AutoSet for Her, APAP), where
            the response of that mode is left alone and only SensAwake is added; 'steps' = a guest mode whose response moves the
            flattening component in whole steps (Mode APAP with the APAP Lowenstein package): there `fl` is a step up of it
   comps    (guest) sum of the three components the mode keeps above the minimum (float variables 0xA2 + 0xD5 + 0x2B) as the
            engine finds them
Outputs: above = level of the APAP above the minimum (goes to the flattening component, float variable 0xA2);
off = SensAwake descent (the floor of the automatic pressure is lowered by it while the factory sum routine runs).
Target pressure = max(4, min(pmin + above, pmax) - off).
In a guest mode `above` is not written (the components belong to the mode); the descent ends at the awake pressure and stays
there, off = (pmin - awake pressure) + comps, whatever the components do meanwhile; an obstructive apnea, a hypopnea, three
flow-limited breaths in a row, a rise of the snore or apnea component (component_event()) or, in 'steps', a step up of the
response end it, and the pressure goes back, at the same rate, to where the response of the mode has it.

Where each number comes from: [card] measured on recordings of a SleepStyle+ Auto (17 sessions, 58 h); [dossier] patents and
training material of the manufacturer; [choice] chosen for this patch."""
import numpy as np

F = np.float32
# --- pressure response --------------------------------------------------------------------------------------------------------
DECAY_TICKS = 1500         # R1: 150 s without an event -> one step down [card: 109 plateaus; dossier: 2.5 min]
#                            one step = 0.5 cmH2O [card]
FL_RUN = 3                 # R2: the current breath and the two before it flow limited -> one response [patent US7882834, steps 226-234]
#                            size of a response (flow limitation / hypopnea), in steps of 0.5 [patent US7882834, fig. 9; checked case by
#                            case on the card]: no pressure decrease yet, or the last moves were increases adding up to 1.0 or more, and
#                            the pressure below 10 -> 1.0 / 1.0 ; else by D = sum of the consecutive decreases: D <= 1.5 -> 0.5 / 1.0 ;
#                            D = 2.0 -> 1.0 / 1.5 ; D = 2.5 -> 1.5 / 1.5. Below 10 a response never takes the pressure above 10 [card].
WAIT_BASE = 100            # R2 / R3: 10 s without another response after an increase [patent: 'waits ten seconds']
WAIT_PER_STEP = 0          # extra wait per step of 0.5 (the SleepStyle applies an increase at 0.1 cmH2O/s; counting the wait from the
#                            end of that ramp, 50 per step, was measured too: 1422 blocks of 1530 against 1435 with 0)
DEC_RESET = 7              # six consecutive decreases count (3.0 -> +1.5, card: 1 case); the count starts again at the seventh [patent, step 722]
HYP_BLOCK = 300            # a hypopnea within 30 s after a flow-limitation response is the same event: no second response [card: 3 cases]
HYP_STEPS = 2              # R3: hypopnea outside the table above (kept for the apnea-style callers)
AP_STEPS = 2               # R4: second obstructive apnea within the window -> +1.0 [card: 1 case; dossier]
EVENT_LIMIT = F(10.0)      # R4: apneas are answered only below 10 cmH2O [patent]; hypopneas are answered above it too [card: 2 cases]
TC_TICKS = 1500            # R4: window between apneas, 2.5 min [dossier]
PAUSE_TICKS = 3000         # R4: 5 min without answering apneas after three answers [dossier]
# --- SensAwake ----------------------------------------------------------------------------------------------------------------
Q = F(16384.0)             # the descent is kept in units of 1 / 16384 cmH2O
SA_RATES_Q = (41, 82, 164, 328)   # R7: per pass = 0.025, 0.05, 0.1, 0.2 cmH2O/s for 1, 2-5, 6-9, more detections [card: median 0.023; steps: dossier]
SA_RETURN_Q = 197          # R7: 0.12 cmH2O/s back [card: median of 48 returns]
P_FLOOR = F(4.0)           # the awake pressure (Start Pressure) is never taken below 4 nor above Min Pressure
AWAKE_RUNS = 2             # R7: breaths in a row that meet the awake condition [calibrated on the card: fp_model_cal.py]
AWAKE_QUIET = 20           # not used since 2026-11-22 (it was R7b: breaths in a row without the condition that stopped a descent)
# awake condition, over the last 5 breaths: mean volume > 1.40 x the baseline and (longest - shortest period) > 0.50 x the mean
# period; in integers: sum of the 5 volumes x 256 > 7 x baseline and (max - min) x 10 > sum of the 5 periods
# --- breath detector ----------------------------------------------------------------------------------------------------------
THR = F(2.0)               # L/min, threshold with hysteresis
MINPH = 5                  # passes (0.5 s) a phase must last
ML_PER_TICK = F(1.6666666) # ml per (L/min) in one pass
BASE0 = 300 * 16           # baseline volume at the start, 1 / 16 ml
OFFQ_MAX = 0x3FFFF         # the descent is kept in 18 bits (15.99994 cmH2O)
ASLEEP, DESC, HOLD, RETURN = 0, 1, 2, 3
MARK = 0xA


class Breaths:
    """breath detector and the window of the last 5 breaths (part of the state)"""
    def __init__(self):
        self.phase = 0; self.tph = 0; self.per = 0; self.vacc = F(0.0)
        self.rn = 0; self.ring = [0] * 5          # volume in units of 16 ml (8 bits) | passes since the breath before (8 bits) << 8
        self.baseq = BASE0

    def step(self, flow):
        """None, or (sumv, sump, maxp, minp, baseline, breaths in the window) when a valid breath has just ended"""
        flow = F(flow); out = None
        if self.tph < 63: self.tph += 1
        if self.per < 255: self.per += 1
        if self.phase != 1 and flow > THR and (self.phase == 0 or self.tph >= MINPH):
            self.phase = 1; self.tph = 0; self.vacc = F(0.0)
        elif self.phase == 1 and flow < -THR and self.tph >= MINPH:
            v = F(self.vacc * F(16.0))
            vq = 65535 if v > F(65535.0) else int(v)
            self.phase = 2; self.tph = 0
            if vq * 4 >= self.baseq:
                x = min(vq, 3 * self.baseq)
                if self.per >= 250:
                    self.rn = 0                                      # a long pause: the window starts again
                else:
                    v8 = min(255, (vq + 128) >> 8)
                    self.ring = self.ring[1:] + [v8 | (self.per << 8)]
                    if self.rn < 5: self.rn += 1
                    ps = [r >> 8 for r in self.ring]
                    out = (sum(r & 0xFF for r in self.ring), sum(ps), max(ps), min(ps), self.baseq, self.rn)
                self.baseq = self.baseq + int((x - self.baseq) / 40)  # C division: towards zero
                self.per = 0
            else:                                                    # too small to be a breath: the baseline comes down
                self.baseq -= self.baseq // 40
                if self.baseq < 40 * 16: self.baseq = 40 * 16
        if self.phase == 1 and flow > F(0.0): self.vacc = F(self.vacc + F(flow * ML_PER_TICK))
        return out


def awake_condition(w):
    sumv, sump, maxp, minp, baseq, rn = w
    return rn == 5 and sumv * 256 > 7 * baseq and (maxp - minp) * 10 > sump


class Model:
    def __init__(self, cond=awake_condition, runs=AWAKE_RUNS, quiet=AWAKE_QUIET):
        self.valid = False; self.cond = cond; self.runs = runs; self.nquiet = quiet; self.log = []
        self.last = 0

    def _respond(self, k, nmax, t):
        self.n = min(self.n + k, nmax); self.decay = 0
        if self.sa in (DESC, HOLD): self.sa = RETURN
        self.log.append((t, k))

    def _obstruction(self, hyp, p, nmax, t):
        """a flow limitation (hyp = 0) or a hypopnea (hyp = 1) has been recognised with the pressure at p"""
        if self.sa in (DESC, HOLD):                                      # at the awake pressure an event only brings the pressure back
            self.sa = RETURN; self.decay = 0; self.log.append((t, 0))
            if not hyp: self.hb = HYP_BLOCK
            return
        if self.sa == RETURN or self.wait: return                        # ignored on the way back and during the wait
        if hyp and self.hb: return                                       # the hypopnea of a flow limitation just answered
        if p < EVENT_LIMIT and (not self.any_dec or self.inc_total >= 2): k = 2
        elif self.dec_count <= 3: k = 2 if hyp else 1
        elif self.dec_count == 4: k = 3 if hyp else 2
        else: k = 3
        if p < EVENT_LIMIT:                                              # below 10 a response does not take the pressure above 10
            room10 = int(F(F(EVENT_LIMIT - p) * F(2.0)) + F(0.5))
            if k > room10: k = room10
        n0 = self.n
        self.n = min(self.n + k, nmax); self.decay = 0
        self.inc_total = min(3, self.inc_total + (self.n - n0)); self.dec_count = 0
        self.wait = min(255, WAIT_BASE + WAIT_PER_STEP * k)
        if not hyp: self.hb = HYP_BLOCK
        self.log.append((t, k))

    def step(self, i):
        now = i['now'] & 0xFFFFFFFF
        pmin = F(i['pmin']); room = F(F(i['pmax']) - pmin)
        pawake = F(i['pstart'])
        if pawake > pmin: pawake = pmin
        if pawake < P_FLOOR: pawake = P_FLOOR
        d = F(pmin - pawake)
        dropq = int(F(d * Q)) if d > F(0.0) else 0
        if dropq > OFFQ_MAX: dropq = OFFQ_MAX
        if room < F(0.0): room = F(0.0)
        nmax = min(63, int(F(F(room * F(2.0)) + F(0.999))))
        roomq = int(F(room * Q))
        sa_on = i['sa_on'] == 1
        oa = i['oa'] & 0xF; hyp = i['hyp'] & 0xF
        kind = i.get('kind', 'own'); own = kind == 'own'; guestq = 0
        if not own:
            level = F(i.get('comps', 0.0))
            if level > room: level = room
            if level > F(0.0): guestq = int(F(level * Q))
        t = now * 0.01
        if not self.valid or ((now - self.last) & 0xFFF) > 50:           # first pass of a therapy (R8)
            self.b = Breaths()
            self.decay = self.fl_run = self.fl_cur = self.awk = 0
            self.tc = self.pause = self.grp = self.det = 0
            self.n = 0; self.quiet = 0; self.offq = 0; self.sa = ASLEEP
            self.any_dec = 0; self.dec_count = 0; self.inc_total = 0; self.wait = 0; self.hb = 0
            self.oa = oa; self.hyp = hyp
            if sa_on and not i['ramp'] and dropq > 0 and guestq == 0: self.sa = HOLD; self.offq = dropq
            self.valid = True
        self.last = now & 0xFFF
        w = self.b.step(i['flow'])
        breath = w is not None; cond = breath and self.cond(w)
        if i['fl']: self.fl_cur = 1
        if i['hold']:                                                    # R9: settling time of the factory
            self.n = 0; self.decay = 0; self.fl_run = 0; self.fl_cur = 0; self.tc = 0; self.grp = 0; self.awk = 0
            self.any_dec = 0; self.dec_count = 0; self.inc_total = 0; self.wait = 0; self.hb = 0
            self.oa = oa; self.hyp = hyp
        else:
            def press():
                level = F(F(0.5) * F(self.n))
                return F(pmin + (room if level > room else level))
            if not own:                                                  # the mode answers the events; here they only end a descent / stay
                self.n = 0
                if hyp != self.hyp or oa != self.oa or (i['fl'] and kind == 'steps'): self.component_event(t)
                self.hyp = hyp; self.oa = oa
            else:
                if self.wait: self.wait -= 1
                if self.hb: self.hb -= 1
                for _ in range((hyp - self.hyp) & 0xF):                  # R3
                    self.decay = 0
                    self._obstruction(1, press(), nmax, t)
                self.hyp = hyp
                for _ in range((oa - self.oa) & 0xF):                    # R4
                    self.decay = 0
                    if self.pause: continue
                    if self.tc and press() < EVENT_LIMIT:
                        self._respond(AP_STEPS, nmax, t)
                        self.grp += 1
                        if self.grp >= 3: self.grp = 0; self.pause = PAUSE_TICKS
                    self.tc = TC_TICKS
                self.oa = oa
                if self.tc:
                    self.tc -= 1
                    if self.tc == 0: self.grp = 0
                if self.pause: self.pause -= 1
            if breath:
                if self.fl_cur:                                          # R2
                    self.decay = 0
                    if self.fl_run < FL_RUN: self.fl_run += 1
                    if self.fl_run >= FL_RUN:
                        if own: self._obstruction(0, press(), nmax, t)
                        else: self.component_event(t)
                else:
                    self.fl_run = 0
                self.fl_cur = 0
                # R7b (2026-11-22): a descent is NOT given up when the breathing settles. On the card the SleepStyle leaves a descent, and
                # the awake pressure, on three flow-limited breaths in a row (the exit trigger of WO2015150997) or on an event: that is
                # what _obstruction() does when it is called in DESC / HOLD.
                if cond:
                    if self.awk <= self.runs: self.awk += 1
                    if self.awk == self.runs and sa_on:
                        if self.sa in (ASLEEP, RETURN) and (self.n or guestq or dropq):
                            self.sa = DESC; self.det = 1; self.quiet = 0
                            self.any_dec = 1; self.inc_total = 0          # a descent of SensAwake counts as 'there has been a decrease'
                        elif self.sa == DESC and self.det < 15: self.det += 1
                        self.log.append((t, 'sa'))
                else:
                    self.awk = 0
            if own and self.sa == ASLEEP:                                # R1
                self.decay += 1
                if self.decay >= DECAY_TICKS:
                    self.decay = 0
                    if self.n:
                        self.n -= 1; self.any_dec = 1; self.inc_total = 0
                        self.dec_count += 1
                        if self.dec_count >= DEC_RESET: self.dec_count = 0
        aboveq = min(self.n * 8192 if own else guestq, roomq)            # R7, R8
        fullq = min(aboveq + dropq, OFFQ_MAX)                            # the whole descent: to the awake pressure
        holdq = dropq if own else fullq                                  # APAP F&P gives its level up there (n = 0); a guest mode keeps its components
        if not sa_on and self.sa != ASLEEP: self.sa = RETURN
        if self.sa == DESC:
            self.offq += SA_RATES_Q[0] if self.det <= 1 else SA_RATES_Q[1] if self.det <= 5 else SA_RATES_Q[2] if self.det <= 9 else SA_RATES_Q[3]
            if self.offq >= fullq:
                self.offq = holdq; self.n = 0; self.sa = HOLD; self.decay = 0
        elif self.sa == HOLD:
            self.offq = holdq
        elif self.sa == RETURN:
            if self.offq <= SA_RETURN_Q: self.offq = 0; self.sa = ASLEEP; self.det = 0
            else: self.offq -= SA_RETURN_Q
        else:
            self.offq = 0
        level = F(F(0.5) * F(self.n))
        self.above = room if level > room else level
        return self.above, self.offq

    def component_event(self, t=0.0):  # called right after step(): the state is live
        """guest modes: an event (or a rise of the snore / apnea component, seen after the engine pass) ends a descent or a stay"""
        if self.valid and self.sa in (DESC, HOLD):
            self.sa = RETURN; self.log.append((t, 0))

    def off(self):
        return F(F(self.offq) * F(1.0 / 16384.0))

    def target(self, i):
        p = min(F(F(i['pmin']) + self.above), F(i['pmax'])) - self.off()
        return float(max(p, P_FLOOR))

    def words(self):
        """the state as the payload keeps it: S0..S6 and the float (see src/apapfp.c)"""
        b = self.b; r = b.ring
        s0 = self.last | (self.decay << 12) | (self.fl_run << 23) | (self.fl_cur << 26) | (self.sa << 27) | (self.awk << 29)
        s1 = self.tc | (self.pause << 11) | (self.grp << 23) | (self.det << 25)
        s2 = MARK | (b.phase << 4) | (b.tph << 6) | (b.per << 12) | (b.rn << 20) | (self.n << 23)
        s3 = self.oa | (self.hyp << 4) | (self.quiet << 8) | (self.offq << 14)
        s4 = r[0] | (r[1] << 16); s5 = r[2] | (r[3] << 16); s6 = r[4] | (b.baseq << 16)
        s7 = self.any_dec | (self.dec_count << 1) | (self.inc_total << 4) | (self.wait << 6) | (self.hb << 14)      # NEW word: not in the v27 payload yet
        assert self.dec_count < 7 and self.hb < 512 and self.inc_total < 4 and self.wait < 256 and self.fl_run <= FL_RUN
        assert self.decay < 2048 and self.fl_run < 8 and self.awk < 4 and self.tc < 2048 and self.pause < 4096 and self.grp < 4 and self.det < 16
        assert b.tph < 64 and b.per < 256 and b.rn < 8 and self.n < 64 and self.quiet < 64 and self.offq <= OFFQ_MAX and b.baseq < 65536
        for x in (s0, s1, s2, s3, s4, s5, s6, s7): assert 0 <= x < 1 << 32
        return (s0, s1, s2, s3, s4, s5, s6, s7), F(b.vacc)
