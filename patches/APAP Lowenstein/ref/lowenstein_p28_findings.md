# Löwenstein P28 (prisma SMART / SOFT) firmware: APAP model, extracted from `Update35298.bin`

Saved by the parent session from the analysis agent's hand-back (2026-11-15). Scripts, Ghidra project, listings and
emulation runs are in this folder. Tags: [PROVEN] = read from code (address given), [RAN] = executed in Unicorn on
the real code, [INFERRED] = interpretation. Cross-checks on `Update28.bin` and `Update35196.bin` are byte-level only.

## Summary

**Layout**
- [PROVEN] Container header is 0x1C bytes (magic 0xCAFEBABE, u32 @+0xC = payload length). Payload loads at
  0x08100200; vector table there, Reset 0x08157155.

**Where the model is**
- [PROVEN] `MC_Model_step` = 0x08161578, one function of 129 084 bytes; init 0x08184348; `MC_Model_U` 0x2006E230;
  `SPR_Config` 0x2006E250 (8 x u32); `SPR_Ctrl` 0x2006E270 (12 B); `MC_Model_Y.SPR_to_CTRL` 0x20063C14.
- [PROVEN] Blower model step 0x0815DEE8 uses `PressSP` (0x20062914) directly. `setEEPAP` (0x20062918) is read
  nowhere, and `Patt*` / `Patmode` belong to a tuning-word test-pattern generator. So APAP and relief are both
  inside `MC_Model_step`.
- Step period is 10 ms: [RAN] slew of 0.01 hPa per call; [PROVEN] the task's /100, /20, /50 dividers.
- Ghidra could not decompile the step function (timeouts). It was analysed by resolved disassembly, Unicorn
  emulation and per-instruction data-flow traces.

**Expiratory relief (softPAP)**
- [PROVEN] Level dispatch at 0x08172B82 handles only 1 and 2; any other value gives no relief. [RAN] level 3
  behaves as off. [PROVEN] the UI parameter is limited to 0..2.
- [PROVEN] Depth by therapy pressure P, floor 4.0 hPa:

| P | level 1 | level 2 |
|---|---|---|
| < 8 | -1.0 | -2.0 |
| 8 to < 12 | -1.3 | -2.5 |
| >= 12 | -1.6 | -3.0 |

- [RAN] Confirmed at P = 6, 10 and 16 for both levels.
- [RAN] + [PROVEN constants] Waveform: fast drop at expiration onset (nominal 0.35 hPa per step = 35 hPa/s), hold
  until T_drop + 50 steps (0.5 s), then a linear return sized to end with the predicted expiration (0.667 hPa/s for
  L1 and 1.29 hPa/s for L2 at 15 bpm; 0.81 hPa/s for L2 at 10 bpm).
- [RAN] Inspiration is untouched for both levels. Level 3 does not exist in this firmware.

**APAP response**
- [PROVEN] Position pct = (P - Pmin) / max(Pmax - Pmin, 0.5) x 100, binned at 25 / 50 / 75 / 100
  (0x08171E08..0x08171E58, 0x081757E4).
- [PROVEN] Step tables per bin, in hPa:

| table | address | <=25 | <=50 | <=75 | <=100 |
|---|---|---|---|---|---|
| T4 (strong up) | 0x081BE9C8 | +1.5 | +1.0 | +1.0 | +0.5 |
| T3 (medium up) | 0x081C6E58 | +1.0 | +1.0 | +0.5 | +0.5 |
| T2 Std (mild up) | 0x081BEC4C | +0.5 | 0 | 0 | 0 |
| T2 dYn (mild up) | 0x081BE8D0 | +0.5 | +0.5 | +0.2 | 0 |
| T1 (down) | 0x081C7484 | -0.25 | -0.25 | -0.5 | -1.0 |

- [PROVEN] Event-count thresholds per bin: {2,2,1,1}, {2,2,1,0}, {3,3,2,1}, {5,4,4,3}.
- [PROVEN] The only table difference between Std and dYn is T2 (selected at 0x08171EEE, `cmp #2`).
- [RAN] 20 s apneas or 30 % hypopneas every 40 s, Pmin 6 / Pmax 16: no reaction to one or two events. First step
  after the third, then 6 -> 7.5 -> 9 -> 10 -> 11, in pairs with one event skipped between pairs. Std and dYn
  identical.
- [RAN] Pressure slews at 1 hPa/s.
- [RAN] + [PROVEN] Apnea-driven rise stops at `SPR_Config[7]` x 0.01 (parameter 38, UI label "P oA", default
  13.0 hPa).
- [RAN] Flattened inspiration gives +0.5 hPa after about 188 s, then every 124 s (dYn).
- [RAN] Snore-like pressure ripple: dYn four steps within 235 s, Std one step after 188 s. Flow ripple alone does
  nothing.
- [RAN] Decay: first decrease 508 s after the last event, 11.0 -> 10.5 (T1 for that bin).
- [PROVEN] Output clamp is [4.0, 20.0] hPa, or [3.6, 20.4] when an internal flag is set.

**Configuration**
- [PROVEN] `SPR_Config` = {softPAP level (p13), softstart time (p19), p12, special pressure, Pmin / CPAP (p9),
  Pmax (p10), sub-mode 1 = Std / 2 = dYn (p15), "P oA" (p38)}. Pressures are in 0.01 hPa.
- [PROVEN] `SPR_Ctrl` = {u8 softstart command, u8 command, 0, 0, u32 = 400, u32 = 0}.
- [PROVEN] Parameter table at 0x081A2B0A (18-byte records). Mode p6: 1 = CPAP, 2 = APAP, and it is not sent to
  the model.

**Missing**
- Exact event -> table mapping and the meaning of the four threshold tables.
- The hold-off rule behind the "two steps then skip one" pattern.
- Detector thresholds for flattening, snore, apnea and hypopnea.
- The conditions of the relief gate.
- How CPAP mode is conveyed to the model.
- Central versus obstructive apnea discrimination (not exercised).
- The older images were only cross-checked by bytes, not emulated.

## (a) Image layout

- [PROVEN] Header, 0x1C bytes: `FF FF FF FF`, `BE BA FE CA`, u32 @+8 (checksum-like, not verified), u32 @+0xC =
  payload length, three u32 @+0x10. 35298: length 0x000D521E = 873018 - 0x1C; version words 3, 17, 6. 28: length
  0xB5F6B; 35196: length 0xA3E94; version words 3, 7, 12 for both.
- [PROVEN] Load base 0x08100200 (`findbase2.py`): 1978 pointer / string hits for this base against at most 123 for
  any other (35298); 1083 hits (28) and 1099 hits (35196) for the same base.
- [PROVEN] Vector table at 0x08100200: SP 0x20080000 (0x20030000 in 28 and 35196), Reset 0x08157155.
- [PROVEN] Reset_Handler 0x08157154 copies .data 0x081CB808 -> 0x20000000..0x20002CCC and 0x081CE4D4 ->
  0x20002CCC..0x20002DA0, then zeroes 0x20002DA0..0x20018660 and 0x20020000..0x2006EC90.
- [PROVEN] The model's double arithmetic goes through soft-float helpers (0x081007CC, 0x08100874, 0x08100E64,
  0x0810050C / 0x08100510, 0x08100D44..); their roles are [INFERRED] from usage.

## (b) Model location

- [PROVEN] `MC_Model_step` 0x08161578, 129 084 B. Only caller is 0x0812EE32 in the SignalProcessing task
  FUN_0812E990. `MC_Model_initialize` 0x08184348, called at 0x0812EAAA; [RAN] it logs
  `MC_LC_EVENT_MODEL_VERSION : 11009`.
- [PROVEN] `MC_Model_U` 0x2006E230: +0x00 s16 flow (cL/min, from `BLW_OUT.SlowFlowBlw` x 100, saturated at 30000);
  +0x04 float `CalcPressMask` (hPa, saturated at 40.0); +0x08 / +0x0A u16 pressure-task message; +0x0C u16 status;
  +0x10 float blower speed; +0x14 u8 brake flag; +0x18 float barometer; +0x1C s16 ambient temperature; +0x20
  8 x u32 `SPR_Config`; +0x40 12 B `SPR_Ctrl`.
- `MC_Model_Y.SPR_to_CTRL` 0x20063C14: [PROVEN] +0 float `PressSP` in hPa, written at 0x0818232C; +4 float =
  therapy pressure before relief, from 0x20065CFC (lands in `BLW_IN.setEEPAP`). [RAN] +0x18 respiratory flow in
  L/min; +0x2C breath phase (2 = inspiration, 1 = expiration).
- [PROVEN] Model RAM spans 0x20063C08-0x2006E2E0; main base 0x20063F60.
- [PROVEN] Blower step 0x0815DEE8, init 0x08160000; `BLW_IN` 0x200628E8; `BLW_OUT` 0x20062888. `Patt*` is a
  decimal-coded pattern generator fed by a tuning word. Humidifier model around 0x081602D0.
- [PROVEN] Debug-signal table: 118 records of 0x44 bytes from 0x081CBA48. `Setpoint` 0x20063C14, `PressSP`
  0x20062914, `setEEPAP` 0x20062918, `DynamicDifPress` 0x200628A0, `Patmode` 0x20062960, `NoiseConspicuous`
  0x20062950.
- [PROVEN] The "Transducer ..." strings are EDF signal headers for SD storage and carry no RAM pointers.

## (c) APAP pressure response

**Structure**
- [PROVEN] Latched config floats: softPAP level 0x20065D84, Pmin x 100 0x20065D94, Pmax x 100 0x20065D98,
  sub-mode 0x20065D9C, "P oA" x 100 0x20065DA0. Working values: Pmin 0x20065DC0, Pmax 0x20065DD0, apnea limit
  0x20065DF8 = cfg7 x 0.01.
- [PROVEN] Target pressure 0x20065DFC is written by a state chart at 0x08175AE6..0x081762BE and at 0x0817F8AA /
  0x0817F962.
- [PROVEN] Relative position and binning: (Pmax - Pmin) floored at 0.5; pct = numerator / range x 100.0; bin value
  25 at 0x08171E58, 50 at 0x081757F2, then 75, else 100.
- [PROVEN] Lookups keyed by the bin, float breakpoints {25,50,75,100} at 0x081BD724, done at
  0x0817587A..0x08175944 (Std) and 0x08171F5A.. (dYn). Tables as in the summary.
- [PROVEN] Threshold tables (int8): 0x081C744C {2,2,1,1}; 0x081C7208 {2,2,1,0}; 0x081C7440 {3,3,2,1}; 0x081BE7B8
  {5,4,4,3}.
- [PROVEN] Application sites: +T4 at 0x08175FFE; +T2 at 0x081761B2; +T3 at 0x0817F872, taken when the event class
  code is 3 or 8, limited by 0x20065E00 and by Pmax; +T1 (negative) at 0x0817F92A, floored at Pmin. Right after the
  T3 step an int8 counter at 0x2006DEF4 is compared with the {3,3,2,1} table value (0x0817F908).
- [PROVEN] The float tables T1, T3, T4 and the breakpoints occur byte-identically in image 28 and in 35196.

**Behaviour** ([RAN], `run3.py` / `run4.py`; 15 bpm sine-like flow of +35 / -23 L/min, Pmin 6, Pmax 16 unless
stated; CSVs in `runs/`)
- Start: `PressSP` is 4.0 for 4 s, then follows a 1 hPa/s ramp up to Pmin.
- Apnea (zero flow for 20 s every 40 s from t = 60): steps at 160.8 (6 -> 7.5), 200.8 (-> 9), 280.8 (-> 10),
  320.8 (-> 11). The apneas ending at 240 and 360 produce no step. Std and dYn are identical.
- Hypopnea (30 % amplitude for 20 s every 40 s): identical sequence at 160.6, 200.6, 280.6, 320.6.
- One apnea (observed to t = 223) and two apneas (to t = 232): no change.
- Pmax 20, "P oA" 13: 6 -> 7.5 -> 9 -> 10.5 (+1.5 because pct is 21 % of the wider range) -> 11.5 -> 12.5 ->
  13.0. The last step is only +0.5. Two further apneas up to t = 544 give no rise.
- Flattened inspiration, plateau 8 L/min, dYn: +0.5 at 248.3, 372.3 and 496.3 s. Std: +0.5 at 248.3 (run stopped
  at 301 s). Plateau 14 L/min: no change in about 300 s.
- Snore-like ripple (+-0.6 hPa alternating each sample on the pressure inputs during inspiration): dYn steps at
  145.6, 169.6, 269.6, 293.6, 393.6 (6 -> 7.5 -> 9 -> 10 -> 11 -> 12); Std a single step at 248.3 (6 -> 7.5) up to
  t = 360. Flow ripple only: nothing up to t = 258.
- Decay (normal breathing continued from 11.0 hPa at t = 360): unchanged until 868.3 s, then 11.0 -> 10.5; no
  further change up to t = 1091.
- Model event flags during each apnea: one flag / duration pair rises about 6 s into the apnea, a second about 8 s
  in. Durations count in 0.1 s.

**Interpretation** [INFERRED]
- T4 is the apnea / hypopnea / snore step; T2 is the flattening step; T1 is the decrease.
- The {3,3,2,1} table explains "nothing before the third event".
- dYn differs from Std in the T2 values above the lowest quartile [PROVEN] and reacts sooner to snore-like ripple
  [RAN]. The code path for the snore difference was not isolated.

**Output stage**
- [PROVEN] `PressSP` = clamp(relief output, lower, upper). Upper 20.0 (20.4 with an internal flag); lower 4.0 (3.6
  with the same flag). The therapy pressure before relief is min(P, 20.0).

## (d) Expiratory relief

- [PROVEN] Level variable 0x20065CD0 is set to the configured level, or to 0 when a truth-table gate fires
  (0x08172A54..0x08172A8A, table 0x081C6F9C). The gate's inputs were not decoded.
- [PROVEN] Dispatch at 0x08172B82: `cmp #1` -> 0x08176570, `cmp #2` -> 0x08176D04, otherwise target = P.
- [PROVEN] Level 1: P < 8.0 -> P - 1.0; P < 12.0 -> P - 1.3, else P - 1.6 (literals 1.3f and 1.6f at 0x08176F54).
- [PROVEN] Level 2: P < 8.0 -> P - 2.0; P < 12.0 -> P - 2.5; else P - 3.0.
- [PROVEN] Floor 4.0 for both.
- [RAN] `run2.py`, P fixed by Pmin = Pmax: P 6 -> minima 5.00 (L1) / 4.00 floored (L2); P 10 -> 8.70 / 7.50;
  P 16 -> 14.40 / 13.00. Level 0 and level 3 both give a constant 10.00.
- Timing: [PROVEN] T_drop = max(dP / 0.35, 1) steps; per-step rate = min(|dP| / N, 0.66); hold ends at T_drop + 50
  steps; a second mark at T_drop + 150 steps; return-ramp sizing uses 0.95 x an expiration-time estimate, capped at
  400 steps, and a 0.6 factor; a final slew limiter of +-0.66 hPa per step.
- [RAN] Waveform, level 2 at P = 10, 4 s breaths: about 60 ms before the phase flip a pre-drop of 0.01 hPa per step
  (0.005 for level 1); then 0.34 hPa per step down to 7.50, reached about 70 ms after expiration onset; held 0.5 s;
  then a linear return at 1.29 hPa/s (0.667 hPa/s for level 1), ending at the next inspiration. With 6 s breaths the
  return takes 3.09 s (0.81 hPa/s) after the same 0.49 s hold. `PressSP` equals P during the whole inspiration.
- [PROVEN] The literal pair 1.3f / 1.6f also exists in image 28 and in 35196.

## (e) Configuration interface and UI ranges

- [PROVEN] `SPR_Config` is built at 0x08147458 from the settings struct 0x20060B88: [0] softPAP level (p13); [1]
  softstart time (p19); [2] p12; [3] 400 at therapy start or a UI value; [4] CPAP pressure / APAP Pmin (p9); [5]
  APAP Pmax (p10); [6] sub-mode (p15); [7] "P oA" (p38).
- [PROVEN] Parameter table 0x081A2B0A, record = {id, s16 offset, flags, size, u32 min, u32 max, u16 default, u16
  step}: p6 mode 1..2 (1 = CPAP, 2 = APAP); p9 pressure / Pmin 400..2000 default 600 step 50; p10 Pmax 400..2000
  default 1600 step 50; p13 softPAP level 0..2 default 0; p15 sub-mode 1..2 (1 = " Std", 2 = " dYn") default 1;
  p19 softstart time 0..45 step 5; p38 "P oA" 1300..2100 default 1300 step 50. Pressures in 0.01 hPa.

## (f) Open questions

1. Which detector output drives T2, T3 and T4, and what each of the four threshold tables counts.
2. The hold-off logic behind "two steps, one skipped" (apnea) and the 24 s / 100 s spacing (snore).
3. The decay timer constant (508 s observed once).
4. Detector thresholds for flattening, snoring, apnea and hypopnea.
5. The relief gate conditions.
6. How CPAP mode reaches the model ([RAN] Pmin = Pmax gives a fixed pressure).
7. The role of p12 and of `SPR_Config[3]`.
8. Whether "P oA" also limits non-apnea rises.
9. Central versus obstructive apnea handling.
10. The header checksum algorithm.

## Files in this folder

Listings: `step_resolved.asm`, `blw_resolved.asm`, `ctl_resolved.asm`, `ui_params.asm`. Decompilation:
`decomp_35298/all2.c`, `decomp_35298/blw_step.c`. Tools: `resolve.py`, `emu.py`, `tracelib.py`, `run1.py`..`run4.py`,
`mk_snap.py`, `mk_snap2.py`, `tr1.py`, `tr2.py`, `ana2.py`, `ana3.py`, `evd.py`, `sl.py`, `dbgtab.py`,
`findbase2.py`. Emulation output: `runs/*.csv`, `runs/*.ybin`, `runs/*.snap`, `runs/trace_*.pkl`.

## Follow-up (2026-11-15): hunt for a softPAP level 3 / trilevel path

Conclusion: no level-3 or trilevel path exists in any of the three images.
- [PROVEN] Complete reader list of the level config in `MC_Model_step`: 0x0817101C (cfg -> float copy), 0x08171BAE
  (latch to 0x20065D84), 0x081764AE (latch -> 0x20065CD0; the gated path writes 0 at 0x08172A86), 0x08172B16 /
  0x08172B8E (the dispatch, `cmp #1` at 0x08172B82, `cmp #2` at 0x08172B88), 0x0817C1E0..0x0817C254 (config range
  check: `cmp r5,#3` at 0x0817C1F4 flags out-of-range only when cfg > 3). The range check is the only place 3 is
  compared: the model interface is defined for 0..3 [INFERRED: shared platform definition], while this model only
  implements 1 and 2.
- [PROVEN] Dispatch fall-through (0x08172B8E..0x08172C22): writes P to all three level signals, then for any non-zero
  value calls an event logger (0x0812E810, id 0x426E) and continues with no relief. [RAN] `lvl3_check.py`: cfg 2 ->
  PressSP 7.50..10.00; cfg 3 -> 10.00..10.00 with the error event on every step; cfg 4 the same.
- [PROVEN] UI maximum of parameter 13 (FUN_08103958, case 0xD): 1 or 2 by device type; no variant yields 3; the table
  record has max 2 in all three images.
- [PROVEN] The relief block has three separate level signals: inspiratory level 0x20065CD8 (clamped copy 0x20065CDC =
  min(., 20.0)), expiratory target 0x20065CEC (0x20065CF0) and end level 0x20065CF8 (0x20065CFC, the value sent in
  the `setEEPAP` slot). Every writer sets the inspiratory level and the end level to P (default branch, level 1,
  level 2); only the expiratory target differs. There is no path, dead or live, where the inspiratory level != P.
- [PROVEN] Hard upper saturation at 0x08177274..0x08177290 (output <= inspiratory level), lower bound = relief target:
  PressSP <= P by construction. [RAN] max PressSP equals P in all relief runs.
- [PROVEN] Telemetry at 0x081823E4..0x081823F4 into `SPR_to_CTRL`: +0x3C relief output, +0x40 = 0x20065CDC, +0x44 =
  0x20065CF0, +0x48 = 0x20065CFC ([INFERRED] the EDF IPAPPressure / EPAPPressure).
- [PROVEN] Blower: `setEEPAP` and `DynamicDifPress` have no reader; no pressure-support term in the blower.
- [PROVEN] The 8.0 and 12.0 breakpoints occur exactly four times, all in the level-1 and level-2 depth blocks; no
  third pressure-dependent table; no disabled gate to force.
- [PROVEN] Older images: Update28 dispatch at 0x08157F0E / 0x08157F18, Update35196 at 0x0815664C / 0x08156656; two
  branches each, then fall-through.
- [INFERRED] This fits the manufacturer's footnote ("only in prisma LINE and prismaLAB"): the P28 model carries the
  three-signal structure and accepts 3 at the interface, but the branch that raises the inspiratory level is in
  another product line's firmware, not in these images.
