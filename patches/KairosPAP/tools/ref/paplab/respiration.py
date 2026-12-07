"""Breath phase/peak observation, separate from therapeutic CPAP/APAP logic.

Inputs are leak-corrected *patient* flow in L/min; positive=inspiration.
Methods are CAUSAL: never inspect future samples. All thresholds are illustrative.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from enum import Enum
import math
import statistics


class BreathEvent(str, Enum):
    INSP_ONSET = 'insp_onset'
    INSP_PEAK = 'insp_peak'
    EXP_ONSET = 'exp_onset'
    EXP_PEAK = 'exp_peak'
    FLOW_LOST = 'flow_lost'


@dataclass(frozen=True)
class BreathObservation:
    time_s: float
    event: BreathEvent
    flow_lpm: float


@dataclass
class BreathForecaster:
    """Robust trimmed-median / EWMA predictor of ti, te; NOT commercial KPAP."""
    initial_ti_s: float = 1.6
    initial_te_s: float = 2.5
    history_len: int = 7
    smoothing: float = 0.30

    def __post_init__(self):
        if self.initial_ti_s <= 0 or self.initial_te_s <= 0 or not 0 < self.smoothing <= 1:
            raise ValueError('Invalid forecaster config')
        self.ti_s = self.initial_ti_s
        self.te_s = self.initial_te_s
        self._ti: deque[float] = deque(maxlen=self.history_len)
        self._te: deque[float] = deque(maxlen=self.history_len)
        self.updates = 0

    def observe(self, ti_s: float | None = None, te_s: float | None = None):
        for duration, hist, attr in ((ti_s, self._ti, 'ti_s'), (te_s, self._te, 'te_s')):
            if duration is None or not math.isfinite(duration) or not 0.35 <= duration <= 10.0:
                continue
            hist.append(duration)
            robust = statistics.median(hist)
            previous = getattr(self, attr)
            setattr(self, attr, (1 - self.smoothing) * previous + self.smoothing * robust)
            self.updates += 1


@dataclass
class BreathTracker:
    """Causal phase tracker with hysteresis and delayed peak recognition.

    IMPORTANT: this is not a medical event classifier. Missing effort, leaks,
    wake breathing and central apneas are not reliably handled.
    """
    flow_threshold_lpm: float = 1.3
    peak_fall_fraction: float = 0.85
    minimum_insp_s: float = 0.28
    minimum_exp_s: float = 0.28
    peak_dwell_s: float = 0.18
    no_flow_timeout_s: float = 2.7
    forecaster: BreathForecaster | None = None

    def __post_init__(self):
        if self.flow_threshold_lpm <= 0 or not 0 < self.peak_fall_fraction < 1:
            raise ValueError('Invalid tracker thresholds')
        if min(self.minimum_insp_s, self.minimum_exp_s, self.peak_dwell_s,
               self.no_flow_timeout_s) <= 0:
            raise ValueError('Invalid tracker timing')
        self.forecaster = self.forecaster or BreathForecaster()
        self.phase = 'unknown'
        self.insp_t: float | None = None
        self.exp_t: float | None = None
        self.max_insp = 0.0
        self.max_exp = 0.0
        self.insp_peak_seen = False
        self.exp_peak_seen = False
        self.last_t: float | None = None
        self.last_nonzero_t: float | None = None
        self.events: list[BreathObservation] = []

    def update(self, t: float, flow: float, valid: bool = True) -> list[BreathObservation]:
        if not math.isfinite(t) or self.last_t is not None and t <= self.last_t:
            raise ValueError('Timestamp must be finite and increasing')
        self.last_t = t
        emitted: list[BreathObservation] = []
        def emit(kind: BreathEvent):
            obs = BreathObservation(t, kind, flow)
            self.events.append(obs)
            emitted.append(obs)

        if not valid or not math.isfinite(flow):
            if self.phase != 'unknown':
                emit(BreathEvent.FLOW_LOST)
            self.phase = 'unknown'
            self.insp_t = self.exp_t = None
            return emitted

        if abs(flow) >= self.flow_threshold_lpm:
            self.last_nonzero_t = t
        elif (self.phase != 'unknown' and self.last_nonzero_t is not None and
              t - self.last_nonzero_t > self.no_flow_timeout_s):
            emit(BreathEvent.FLOW_LOST)
            self.phase = 'unknown'
            self.insp_t = self.exp_t = None
            return emitted

        if self.phase == 'unknown':
            if flow > self.flow_threshold_lpm:
                self.phase = 'inspiration'
                self.insp_t = t
                self.max_insp = flow
                self.insp_peak_seen = False
                emit(BreathEvent.INSP_ONSET)
            elif flow < -self.flow_threshold_lpm:
                self.phase = 'expiration'
                self.exp_t = t
                self.max_exp = -flow
                self.exp_peak_seen = False
            return emitted

        if self.phase == 'inspiration':
            assert self.insp_t is not None
            self.max_insp = max(self.max_insp, flow)
            if (not self.insp_peak_seen and t - self.insp_t >= self.peak_dwell_s and
                    flow > 0 and flow <= self.max_insp * self.peak_fall_fraction):
                self.insp_peak_seen = True
                emit(BreathEvent.INSP_PEAK)
            if flow < -self.flow_threshold_lpm and t - self.insp_t >= self.minimum_insp_s:
                self.forecaster.observe(ti_s=t - self.insp_t)
                self.phase = 'expiration'
                self.exp_t = t
                self.max_exp = -flow
                self.exp_peak_seen = False
                emit(BreathEvent.EXP_ONSET)

        elif self.phase == 'expiration':
            assert self.exp_t is not None
            self.max_exp = max(self.max_exp, -flow)
            if (not self.exp_peak_seen and t - self.exp_t >= self.peak_dwell_s and
                    flow < 0 and -flow <= self.max_exp * self.peak_fall_fraction):
                self.exp_peak_seen = True
                emit(BreathEvent.EXP_PEAK)
            if flow > self.flow_threshold_lpm and t - self.exp_t >= self.minimum_exp_s:
                self.forecaster.observe(te_s=t - self.exp_t)
                self.phase = 'inspiration'
                self.insp_t = t
                self.max_insp = flow
                self.insp_peak_seen = False
                emit(BreathEvent.INSP_ONSET)
        return emitted
