"""KPAP COMFORT LAYER ONLY. No CPAP titration, APAP event scoring or hardware.

Reconstruction from clinical trial + patent. Defaults are ALL assumptions except
published 6-10+ cmH2O drop schedule and 5 cmH2O relief floor. The controller
receives a base pressure from an independent therapeutic-pressure module.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
from .respiration import BreathEvent, BreathTracker, BreathForecaster


class Stage(str, Enum):
    BASE = 'BASE'
    FIRST_DROP = 'FIRST_DROP'
    SECOND_DROP = 'SECOND_DROP'
    EARLY_EXPIRATION = 'EARLY_EXPIRATION'
    EXPIRATORY_RECOVERY = 'EXPIRATORY_RECOVERY'


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def two_drops(base: float, *, mode: str = 'trial',
              custom_first: float = 2.0, custom_second: float = 3.0,
              floor: float = 5.0) -> tuple[float, float]:
    """Published study: at 6:1+0, 7:1+1, 8:2+1, 9:2+2, >=10:2+3.

    5 is modeled as 0+0 because the cited floor prevents a drop.
    Between integer settings, LINEAR interpolation is our hypothesis.
    At base <5, relief is disabled; do not raise the clinician's base value.
    """
    if not math.isfinite(base) or not math.isfinite(floor) or base < 0 or floor < 0:
        raise ValueError('Invalid base/floor')
    if mode not in ('trial', 'custom'):
        raise ValueError('Unknown schedule mode')
    if mode == 'trial':
        table = ((5., 0., 0.), (6., 1., 0.), (7., 1., 1.),
                 (8., 2., 1.), (9., 2., 2.), (10., 2., 3.))
        if base <= 5:
            a, b = 0., 0.
        elif base >= 10:
            a, b = 2., 3.
        else:
            left = int(math.floor(base)) - 5
            frac = base - table[left][0]
            a = table[left][1] * (1 - frac) + table[left+1][1] * frac
            b = table[left][2] * (1 - frac) + table[left+1][2] * frac
    else:
        a, b = custom_first, custom_second
    if not all(math.isfinite(x) and x >= 0 for x in (a,b)):
        raise ValueError('Drops must be finite/nonnegative')
    budget = max(0.0, min(5.0, base - floor))
    a = min(a, budget)
    b = min(b, budget - a)
    return a, b


@dataclass
class RecoveryLearner:
    """Adjust modeled recovery duration based on prior expiratory completion.

    The PATENT discusses faster/slower TT when too late/early, but does not
    disclose this gain rule. This implementation is a hypothetical learner.
    """
    duration_scale: float = 1.0
    target_margin_s: float = 0.14
    learning_rate: float = 0.25
    minimum_scale: float = 0.50
    maximum_scale: float = 1.50
    last_margin_s: float | None = None
    adaptations: int = 0

    def learn(self, margin_s: float) -> None:
        if not math.isfinite(margin_s):
            return
        self.last_margin_s = margin_s
        self.adaptations += 1
        # Finish early (large margin): slow down. Finish late: speed up.
        self.duration_scale = max(self.minimum_scale, min(self.maximum_scale,
            self.duration_scale + self.learning_rate * (margin_s - self.target_margin_s)))


@dataclass(frozen=True)
class KPAPSnapshot:
    t_s: float
    pressure_base_cm: float
    pressure_target_cm: float
    relief_cm: float
    stage: str
    respiratory_phase: str
    predicted_ti_s: float
    predicted_te_s: float
    adaptive_recovery_scale: float
    status: str


@dataclass
class KPAPConfig:
    enabled: bool = True
    drop_mode: str = 'trial'
    custom_first: float = 2.0
    custom_second: float = 3.0
    floor_cm: float = 5.0
    first_ramp_s: float = 0.20
    second_ramp_s: float = 0.30
    recovery_start_fraction_e: float = 0.50
    recovery_end_fraction_e: float = 0.86
    minimum_recovery_s: float = 0.16
    adaptive: bool = True

    def __post_init__(self):
        if not 0 <= self.recovery_start_fraction_e < self.recovery_end_fraction_e <= 1:
            raise ValueError('Invalid recovery fractions')
        if min(self.first_ramp_s, self.second_ramp_s, self.minimum_recovery_s) <= 0:
            raise ValueError('Nonpositive ramp duration')
        if self.floor_cm <= 0:
            raise ValueError('Nonpositive floor')


class KPAPComfort:
    """Independent, causal comfort-layer reference simulator.

    Input: t [s], patient leak-corrected signed flow [L/min], therapeutic
    base [cmH2O] from CPAP OR APAP. Output: pressure TARGET [cmH2O].
    The output is not motor speed and is not actual delivered mask pressure.
    """
    def __init__(self, config: KPAPConfig | None = None,
                 tracker: BreathTracker | None = None,
                 learner: RecoveryLearner | None = None):
        self.cfg = config or KPAPConfig()
        self.tracker = tracker or BreathTracker(forecaster=BreathForecaster())
        self.learner = learner or RecoveryLearner()
        self.stage = Stage.BASE
        self.insp_start: float | None = None
        self.peak_detected_t: float | None = None
        self.exp_start: float | None = None
        self.exp_peak_seen = False
        self.recovery_started_t: float | None = None
        self.recovery_duration_s: float | None = None
        self.recovery_start_relief_cm: float | None = None
        self.last_t: float | None = None
        self.status = 'initial'
        self.transitions: list[tuple[float, str]] = []

    def _stage(self, t: float, stage: Stage):
        if self.stage != stage:
            self.stage = stage
            self.transitions.append((t, stage.value))

    def _phase_relief(self, t: float, a: float, b: float) -> float:
        if self.stage == Stage.FIRST_DROP and self.insp_start is not None:
            return a * smoothstep((t - self.insp_start) / self.cfg.first_ramp_s)
        if self.stage in (Stage.SECOND_DROP, Stage.EARLY_EXPIRATION):
            first = a if self.insp_start is None else a * smoothstep((t-self.insp_start) / self.cfg.first_ramp_s)
            second = (b * smoothstep((t - self.peak_detected_t) / self.cfg.second_ramp_s)
                      if self.peak_detected_t is not None else 0.0)
            return first + second
        if self.stage == Stage.EXPIRATORY_RECOVERY and self.recovery_started_t is not None:
            assert self.recovery_duration_s is not None
            begin = self.recovery_start_relief_cm if self.recovery_start_relief_cm is not None else a+b
            return begin * (1.0 - smoothstep((t-self.recovery_started_t) / self.recovery_duration_s))
        return 0.0

    def update(self, t: float, patient_flow_lpm: float, base_pressure_cm: float,
               signal_valid: bool = True) -> KPAPSnapshot:
        if not math.isfinite(t) or self.last_t is not None and t <= self.last_t:
            raise ValueError('Time must be strictly increasing')
        if not math.isfinite(base_pressure_cm) or not 0 <= base_pressure_cm <= 30:
            raise ValueError('Invalid base pressure')
        self.last_t = t
        evts = self.tracker.update(t, patient_flow_lpm, valid=signal_valid)
        a, b = two_drops(base_pressure_cm, mode=self.cfg.drop_mode,
                         custom_first=self.cfg.custom_first,
                         custom_second=self.cfg.custom_second, floor=self.cfg.floor_cm)
        if not self.cfg.enabled or base_pressure_cm <= self.cfg.floor_cm:
            self._stage(t, Stage.BASE)
            self.status = 'disabled_or_floor'
        elif not signal_valid or not math.isfinite(patient_flow_lpm):
            self._stage(t, Stage.BASE)
            self.status = 'invalid_signal_base_requested'
        else:
            for event in evts:
                if event.event == BreathEvent.FLOW_LOST:
                    self._stage(t, Stage.BASE)
                    self.status = 'flow_lost_base_requested'
                    self.recovery_started_t = None
                elif event.event == BreathEvent.INSP_ONSET:
                    if (self.cfg.adaptive and self.recovery_started_t is not None and
                            self.recovery_duration_s is not None):
                        expected_finish = self.recovery_started_t + self.recovery_duration_s
                        self.learner.learn(t - expected_finish)
                    self.insp_start = t
                    self.peak_detected_t = None
                    self.exp_start = None
                    self.exp_peak_seen = False
                    self.recovery_started_t = None
                    self.recovery_duration_s = None
                    self.recovery_start_relief_cm = None
                    self._stage(t, Stage.FIRST_DROP)
                    self.status = 'first_drop_after_flow_onset'
                elif event.event == BreathEvent.INSP_PEAK:
                    if self.stage == Stage.FIRST_DROP:
                        self.peak_detected_t = t
                        self._stage(t, Stage.SECOND_DROP)
                        self.status = 'second_drop_after_causal_peak'
                elif event.event == BreathEvent.EXP_ONSET:
                    self.exp_start = t
                    self.exp_peak_seen = False
                    self._stage(t, Stage.EARLY_EXPIRATION)
                    self.status = 'early_expiration_hold'
                elif event.event == BreathEvent.EXP_PEAK:
                    self.exp_peak_seen = True
            if (self.stage == Stage.EARLY_EXPIRATION and self.exp_start is not None
                    and self.exp_peak_seen and
                    t - self.exp_start >= self.cfg.recovery_start_fraction_e*self.tracker.forecaster.te_s):
                self.recovery_started_t = t
                self.recovery_start_relief_cm = self._phase_relief(t, a, b)
                dur_nominal = ((self.cfg.recovery_end_fraction_e-self.cfg.recovery_start_fraction_e)
                               * self.tracker.forecaster.te_s)
                self.recovery_duration_s = max(self.cfg.minimum_recovery_s,
                                                dur_nominal * self.learner.duration_scale)
                self._stage(t, Stage.EXPIRATORY_RECOVERY)
                self.status = 'expiratory_recovery'
            if (self.stage == Stage.EXPIRATORY_RECOVERY and
                    self.recovery_started_t is not None and
                    self.recovery_duration_s is not None and
                    t >= self.recovery_started_t + self.recovery_duration_s):
                self._stage(t, Stage.BASE)
                self.status = 'end_expiratory_therapy'

        relief = min(a+b, max(0., self._phase_relief(t, a, b)))
        target = base_pressure_cm - relief
        if base_pressure_cm >= self.cfg.floor_cm:
            target = max(self.cfg.floor_cm, target)
        target = min(base_pressure_cm, target)
        return KPAPSnapshot(
            t_s=t, pressure_base_cm=base_pressure_cm, pressure_target_cm=target,
            relief_cm=base_pressure_cm-target, stage=self.stage.value,
            respiratory_phase=self.tracker.phase,
            predicted_ti_s=self.tracker.forecaster.ti_s,
            predicted_te_s=self.tracker.forecaster.te_s,
            adaptive_recovery_scale=self.learner.duration_scale, status=self.status)
