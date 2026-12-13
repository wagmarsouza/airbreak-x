# KPAP comfort layer (KairosPAP-style) for SX567-0401 ASV

## Revision 2026-12-12: no clock, the SD card line, and KPAP against EPR

This revision replaces the build of 2026-11-22. `patch.json`, `payload/`, `src/` and `tools/` of both variants are
those of this revision. Three things changed in the function, and the input images are now stated in full.

### What changed

1. **The shape of the relief follows the breath, with no clock (2026-11-29).** The study model times every piece
   (ramps in seconds, an expiration time predicted from the breaths before). In closed loop, on a lung model, the
   return of the pressure at the end of expiration was taken by the layer for a new inspiration, and the layer
   cycled by itself (up to 11 "inspirations" counted for one real breath). The sizes of the two drops are unchanged
   (6 → 1 + 0, 7 → 1 + 1, 8 → 2 + 1, 9 → 2 + 2, 10 and above → 2 + 3 cmH2O, never more than min(5, pressure − 5),
   none at 5 cmH2O and below). What times them is now the breath in course:
   * inspiration is recognised when 17.5 ml have been breathed in without interruption; the first drop is complete
     at 60 ml; the second starts once the flow has fallen to 85 % of its peak and is complete 100 ml later;
   * expiration is recognised at 15 ml out, after at least 50 ml in; the relief is held until 60 % of the inspired
     volume has been breathed out and is given back, linearly with the volume, until 95 %;
   * the only limit "per pass" is how far the command may move from one pass of 10 ms to the next (0.66 cmH2O).
   Sections 3.3, 6.2, 6.3 and 6.4 below describe the timed model of the earlier builds and no longer describe the
   code; `src/kpap.c` (`kp_step`) is the reference.
2. **The expiratory line of the SD card is continuous (2026-12-05).** The card samples the expiratory pressure
   (float variable 0x91) every 2 s. From 2026-11-29 the routine lowered it only on the passes with relief above
   zero, so consecutive samples fell now in inspiration, now in expiration, and the line drawn was a sawtooth.
   `kp_epr_step` now lowers it on every pass while KPAP is following the breathing (a phase of the breath known,
   the state not older than 0.5 s), by the largest relief KPAP gives at that pressure. Nothing reads that variable
   to control pressure.
3. **KPAP and the factory EPR never act together, and the last setting wins (2026-12-08).** Until this revision the
   two reliefs were simply added (seen on an SD card: with EPR 3 and KPAP On the mask pressure never reached the
   therapy pressure). Now, in a Mode in which the KPAP row is offered:
   * storing **KPAP On** puts the **EPR** setting at Off: the EPR row shows Off as soon as the list is refreshed,
     and the EPR Type / EPR Level rows hide as they do whenever EPR is Off;
   * storing **EPR On** puts the **KPAP** setting at Off;
   * if both are found On without either row having been stored (a device that was already set so), KPAP stays and
     EPR goes to Off the next time the Settings list is shown; until then the factory EPR is kept idle on every
     pass, so the two do not add up from the first therapy on.
   No row is locked. "KPAP is offered" is read from the Mode mask of this patch's own record in the menu registry,
   so a later package that brings KPAP to more Modes extends the rule without touching this code.

### Input images, and what this patch needs from airbreak-plus

Neither variant can be applied to a factory image, and `apply_patch.py` refuses any input whose SHA-1 is not the
one below. The path from a factory image is:

| Step | Image | SHA-1 |
|---|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `S10-ASV-SX567-0401_All.bin` | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | the base image | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | base + KPAP | `0e6d4604fa093dc1a6ccec96d03accf5cc7de69c` |

The base image is not the work of this collection. It is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
only repackages that output as a byte-exact patch and lists, in its section 4, the airbreak-plus option set that
produces it. What this patch uses of it:

| From airbreak-plus | Used here for |
|---|---|
| `patch-custom-settings`: the custom-menu registry (records of 8 bytes from `0x0806377E`) | one new record makes the KPAP row visible per Mode; the same record is read by the rule of point 3 |
| `patch-custom-settings`: the reclaimed Reminder option variables | the setting is stored in RXM (id `0x023D`), which that patch had freed |
| `patch-custom-settings`: the hook at the Mask call of the Settings list (`0x08062414` → `0x080FF228`) | the KPAP row is appended there and the airbreak-plus hook is then called, unchanged |

Nothing of the iVAPS, AutoEPAP or ASV range patches of the base is called by the KPAP code. Only the base image
itself was used as input: a factory image patched with a smaller airbreak-plus option set was not tried.
All the other routines called are factory code of SX567-0401 (addresses from airbreak's `s10_0401_stubs.S` and
from this project's own reading of the image).

### Changes to the image in this revision

13 regions, 2355 bytes in each variant. New since 2026-11-22: the third code block and the second hook.

| Address | Bytes | Region | Before | After |
|---|---|---|---|---|
| `0x0800894A` | 1 | `var_name_string` | `de` | `7d` |
| `0x08008954` | 2 | `var_option_strings` | `de00` | `3e01` |
| `0x08020994` | 28 | `string_125_pointers` | 7 pointers to the factory texts | 7 pointers to the new text (differs per variant) |
| `0x08022C00` | 576 | `comfort_rule_code` | erased flash | `payload/kpap_comfort_rule.bin` (**new**) |
| `0x0803BD00` | 176 | `card_record_code` | erased flash | `payload/kpap_card_record.bin` (was 132 bytes) |
| `0x0803F400` | 1512 | `payload_code` | erased flash | `payload/kpap_code.bin` (was 1692 bytes) |
| `0x0803FF5D` (`.`) / `0x0803FD5A` (`from_v22`) | 35 | `texts` | erased flash | "KPAP" in the seven languages |
| `0x08061FBA` | 1 | `list_capacity` | 79 (`.`) / 80 (`from_v22`) | one more |
| `0x08062414` | 4 | `hook_mask_item` | `9cf008ff` (`.`) / `fdf79efb` (`from_v22`) | `ddf7cffa` = `bl kp_menu_hook` |
| `0x0806256E` | 4 | `hook_epr_row` | `03f0f1fb` = `bl 0x08065D54` | `c0f79dfb` = `bl kp_hook_epr` (**new**) |
| `0x080637C6` (`.`) / `0x080637CE` (`from_v22`) | 8 | `menu_registry_record` | erased flash | `7f003d0203000000` |
| `0x080F886C` | 4 | `epr_step_pointer` | `81c00b08` | `01bd0308` |
| `0x080F93D0` | 4 | `pressure_final_pointer` | `93c90b08` | `33f40308` |

The new block at `0x08022C00`–`0x08022E3F` (factory-erased flash of the configuration block, free in every image of
this collection) holds:

* `kp_in_charge` (`0x08022C00`): KPAP On and the Mode in use in the mask of this patch's registry record;
* the routines of the EPR row: entry 12 (refresh; stores EPR = Off while KPAP is in charge), the store routine of a
  row edited in place (entry 29) and of a row with a page (entry 3 of its option set), both followed by "EPR stored
  On while KPAP is in charge → KPAP = Off";
* `kp_hook_epr` (`0x08022CAC`), on the call at `0x0806256E` that creates the EPR row (the only place in the image
  that creates a row for variable `0x0232`): the row is created by the factory routine as before and then gets,
  according to its class, one of the tables below;
* copies of three factory method tables with only the entries named replaced: row edited in place (`0x080F2BB0`,
  entries 12 and 29), row with a page (`0x080F370C`, entry 12), option set (`0x080F5674`, entry 3). No factory
  routine and no factory table is modified.

`kp_epr_step` (`0x0803BD00`) also sets byte `0x15` of the factory EPR module to 0 before calling the factory pass
routine while KPAP is in charge: that byte is the module's state (0 off, 1 acting, 2 leaving), and with 0 the
factory routine takes its own "off" branch (relief term 0, expiratory pressure = therapy pressure).

Output images and checksums (configuration block / application block):

| Variant | Output SHA-1 | Checksums |
|---|---|---|
| `.` | `0e6d4604fa093dc1a6ccec96d03accf5cc7de69c` | `d691` / `9213` |
| `from_v22/` (v23) | `a45a982f00099a54f56c83e67814659e9f183fde` | `75dd` / `ad92` |

### What was run on this revision

* `apply_patch.py`: apply and revert give the output and the input image of each variant, byte for byte.
* `src/build_payload.py`: the three blocks rebuilt from `src/kpap.c` equal the stored ones (the 78 table words that
  hold factory entries are listed, not compared); hook instructions and method pointers equal `patch.json`.
* `tools/check_stack.py`: no injected byte shared with any package of the chain behind each variant.
* `tools/unit_test_kpap.py` (Unicorn, the factory final-pressure routine running), on base → base + KPAP and on
  v22 → v23: ALL PASSED. It includes the closed loop with a lung model at four breathing patterns and four
  pressures (one inspiration seen per real breath everywhere) and, as a control, the build of 2026-11-22 in the same
  loop (up to 11 inspirations seen per breath).
* The rule of point 3, in Unicorn with the factory EPR routine running (prepared by the factory routine
  `0x080BC370`) and the factory final-pressure routine running: with KPAP On, EPR On and EPR Off give the same
  command, the same relief term and the same SD card line on every one of 3200 passes; with KPAP Off, EPR acts as
  in the previous build on every pass; the row routines store what the rule says and nothing else, in every case
  tried (Modes with and without KPAP, both classes of row). 71 of 71 checks on v23. On base + KPAP 69 of 71: the
  two that differ compare the relief of KPAP itself with the build of 2026-11-22, whose shape was the timed one.
  As a control, in the build of 2026-12-05 the same test shows the two reliefs adding up (lowest command 6.28
  against 9.28 cmH2O at 14 hPa).
* In the emulator, without a window, on an image of the author's own build that carries every later package of
  this collection (and one step that is not part of it): in Mode AutoSet, EPR On shows the EPR Type row; storing
  KPAP On puts EPR at Off and hides that row; storing EPR On again puts KPAP at Off. The base + KPAP image and v23
  themselves were not run in the emulator in this revision.
* The scripts of the last two points use the test harness of another package and are not part of this folder.
* `tools/check_readme.py` does not pass on this file: it also checks the byte listings of the sections written for
  the earlier builds.

Not tested: any device. Nothing here shows what pressure a device delivers, and the comfort layer remains a
reconstruction of a study, not a validated algorithm.

> **State of this document.** Everything below this section was written for earlier builds (2026-11-15 and
> 2026-11-22). Where it gives the SHA-1 of an output image, checksums, region counts, sizes, byte listings of the
> payload, or the timing of the relief, this section is the one that holds.

## Revision 2026-11-22: the relief on the SD card

With KPAP On the detail file of the SD card showed the same value on its two pressure lines (`Press.2s` and
`EprPress.2s`): the factory code takes the second one from float variable 0x91, which only the factory expiratory
relief (EPR) routine writes, and KPAP takes its relief from the final pressure command, after that routine.

* New routine `kp_epr_step` (132 bytes at 0x0803BD00-0x0803BD83, factory-erased flash) on the pointer at 0x080F886C
  (pass routine of the EPR module, was 0x080BC081). It calls the factory routine and then, with KPAP On in Mode CPAP
  or AutoSet and the breathing phase known, lowers variable 0x91 by the largest relief KPAP gives at that pressure,
  min(5, pressure - 5), never below 5 cmH2O. Nothing reads that variable to control pressure.
* The older code is byte for byte where it was (1692 bytes at 0x0803F400-0x0803FA9B). Its area is now stated as
  0x0803F400-0x0803FAFF: 0x0803FB00 onwards belongs to the Res Run Hours package.
* 11 regions, 1911 bytes. Output images: base + KPAP `49ddd7492a9a90330909c8b817c5e5519d5b1f91` (checksums a20c /
  b3ed); v23 `eefebdda0e549adcedc3691aad44a44a00af5623` (a8ff / 8c6c).
* Proven in Unicorn on the image that carries every package (v27 of this revision), 153 behaviour checks: therapy
  variables equal, pass by pass, to those of the previous v27 except variable 0x91, and that one equal to the lowest
  pressure command of each breath, in Mode CPAP, AutoSet, APAP F&P, AutoSet for Her and APAP. Not run in the emulator.

> **State of this document.** The sections below this one were written for the previous build. Where they give the
> SHA-1 of an output image, its checksums, the region count, or byte listings of a routine named here as changed or
> moved, the numbers of this revision are the ones that hold; `patch.json`, `payload/`, `src/` and `tools/` of every
> variant are those of this revision, and `src/build_payload.py` and `tools/check_stack.py` pass on them.


This patch adds one setting, **KPAP** (Off / On), to the clinical **Settings** list, and the
function it switches. The item is shown only when **Mode** is **CPAP** or **AutoSet**: after
**Set Pressure** in CPAP, after **Min Pressure** in AutoSet, in both cases right before **Mask**.

- **Off** (default): nothing changes. The pressure command is the factory one on every pass of the
  therapy loop, in every mode.
- **On**, in CPAP and AutoSet only: the pressure command is lowered within each breath. A first
  drop starts with inspiration, a second one at the inspiratory flow peak, the lower pressure is
  held into early expiration, and the pressure is given back before the end of expiration. The
  therapy pressure itself (the CPAP setting, the pressure the AutoSet algorithm chooses, the ramp)
  is computed by the factory code exactly as before; the layer only subtracts its relief from the
  final command.

**What this is and is not.** The layer is a port of the reference model in the study package
`KPAP_reconstrucao_modular_v2` (`src/paplab/kpap.py`, `respiration.py`). That study is an
independent reconstruction from publications about KairosPAP; it is not SleepRes firmware and it
says so itself. According to the study, what comes from publications is: two inspiratory drops,
recovery by the end of expiration, the drop schedule for 6 to 10 cmH2O and above, and the 5 cmH2O
relief floor. Everything else (flow thresholds, ramp durations, the smoothstep curves, the
prediction of the expiration time, the adaptive recovery duration) is an assumption of the study.
The study states that its model has no safety validation and is not meant to be connected to a
device. This patch reproduces that model faithfully (section 8.1); it does not validate it. No
measurement on a device or a patient was made.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are two variants of the same patch, for two input images (ASV line only):

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | base → base + KPAP (`…-0401-KPAP.bin`) | `60d7846b…` → `0e6d4604fa093dc1a6ccec96d03accf5cc7de69c` |
| `from_v22/` | v22 → **v23** (`…_v23_…_RampAuto_AutoLight_KPAP.bin`) | `015b8e5a…` → `a45a982f00099a54f56c83e67814659e9f183fde` |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. The v22 image is the output
of the *Auto Light* package (`from_v21/`). This file describes the base variant; section 11 lists
what differs in the other.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 9 regions (1775 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/kpap_code.bin` | 1692 bytes of code injected at `0x0803F400` |
| `payload/kpap.lst`, `payload/kpap.sym` | Disassembly and symbol map of the payload |
| `src/kpap.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_kpap.py` | Runs the patched pressure routine in Unicorn against the reference model (section 8.1) |
| `tools/ref/paplab/` | The two reference files of the study, copied unchanged (`kpap.py`, `respiration.py`) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8.2 |
| `from_v22/` | The other variant: `patch.json`, `apply_patch.py`, `payload/` (section 11) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1, checks that every patched site holds the expected
bytes, writes the new bytes, recomputes the block checksums and checks the SHA-1 of the result. If
anything does not match, nothing is written. For the v22 image use the `apply_patch.py` inside
`from_v22/`.

## 3. Background

### 3.1 Where the factory firmware forms the pressure command

The therapy code is a set of modules, each with an enter routine and a per-pass routine in a
method table. One module is active in every running mode (1 to 9): its object is at RAM
`0x20017E90`, its method table at `0x080F93B8`, and the entry at `0x080F93D0` is its per-pass
routine, `0x080BC992` (`pressure_limit_max_difference` in airbreak-plus):

```
080BC992  00 b5        push    {lr}
080BC994  2d ed 02 8b  vpush   {d8}
080BC998  85 b0        sub     sp, #0x14
080BC99A  29 21        movs    r1, #0x29
080BC99C  04 a8        add     r0, sp, #0x10
080BC99E  e3 f7 44 ff  bl      #0x80a082a          address of float variable 0x29
080BC9A2  2d 21        movs    r1, #0x2d
080BC9A4  03 a8        add     r0, sp, #0xc
080BC9A6  e3 f7 40 ff  bl      #0x80a082a          0x2D
080BC9AA  0d 21        movs    r1, #0xd
080BC9AC  02 a8        add     r0, sp, #8
080BC9AE  e3 f7 3c ff  bl      #0x80a082a          0x0D
080BC9B2  03 98        ldr     r0, [sp, #0xc]
080BC9B4  90 ed 00 0a  vldr    s0, [r0]
080BC9B8  04 98        ldr     r0, [sp, #0x10]
080BC9BA  d0 ed 00 0a  vldr    s1, [r0]
080BC9BE  02 98        ldr     r0, [sp, #8]
080BC9C0  30 ee 20 8a  vadd.f32 s16, s0, s1        0x2D + 0x29
080BC9C4  90 ed 00 0a  vldr    s0, [r0]
080BC9C8  b4 ee 48 0a  vcmp.f32 s0, s16
080BC9CC  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080BC9D0  48 bf        it      mi
080BC9D2  b0 ee 40 8a  vmov.f32 s16, s0            not above 0x0D
080BC9D6  2a 21        movs    r1, #0x2a
080BC9D8  01 a8        add     r0, sp, #4
080BC9DA  e3 f7 26 ff  bl      #0x80a082a          0x2A
080BC9DE  34 21        movs    r1, #0x34
080BC9E0  00 a8        add     r0, sp, #0
080BC9E2  e3 f7 22 ff  bl      #0x80a082a          0x34
080BC9E6  00 98        ldr     r0, [sp]
080BC9E8  90 ed 00 0a  vldr    s0, [r0]
080BC9EC  01 98        ldr     r0, [sp, #4]
080BC9EE  38 ee 00 0a  vadd.f32 s0, s16, s0
080BC9F2  05 b0        add     sp, #0x14
080BC9F4  80 ed 00 0a  vstr    s0, [r0]            0x2A = min(0x2D + 0x29, 0x0D) + 0x34
080BC9F8  bd ec 02 8b  vpop    {d8}
080BC9FC  00 bd        pop     {pc}
```

The therapy variables are two tables in RAM: integers at `0x2000E750 + 4·n`, floats at
`0x2000E948 + 4·n`. Those used here:

| Variable | Meaning | Source |
|---|---|---|
| float `0x2D` | therapy pressure after the ramp, cmH2O | this project (Ramp Auto) |
| float `0x29` | support or relief term added to it (the factory expiratory relief is a negative value here) | airbreak-plus `cmd_ps` |
| float `0x0D` | pressure ceiling (30.0 in modes 1 to 8, 25.0 in ASV) | read from RAM copies |
| float `0x34` | offset added last (0 in every RAM copy read) | read from RAM copies |
| float `0x2A` | final pressure command, cmH2O | airbreak-plus `p_command` |
| float `0x25` | patient flow with the leak removed, L/min, positive in inspiration | airbreak-plus `flow_compensated` |
| integer `0x00` | pass counter of the therapy loop, 10 ms per count | this project |
| integer `0x6F` | running mode: 1 CPAP, 2 AutoSet / APAP / AutoSet for Her, 3 VAuto, 4 S / ST / PAC, 6 iVAPS, 8 S with Easy-Breathe, 9 ASV | airbreak-plus `therapy_mode` |

airbreak-plus calls the entry at `0x080F93D0` its universal per-pass pressure slot and replaces it
for some of its own features. In the images of this project it still holds the factory value.

### 3.2 The clinical Settings list and the airbreak-plus menu registry

These are described in the README of the *Roof 12cmH2O* package (sections 5.4 to 5.6). In short:
the Settings list is created with a fixed capacity (`movs r2, #n` at `0x08061FBA`); the Mask item
is appended by the call at `0x08062414`, which in the base image already goes to airbreak-plus's
therapy-section hook (`0x080FF228`); and airbreak-plus keeps a registry of 8-byte records
`{container, flags, variable, mode mask}` starting at `0x0806377E`. Its mode-change handler sets
the visibility of each registered variable from the mode mask (bit n = Mode value n), which is
what shows or hides an item per mode.

### 3.3 The reference model

`P_target(t) = B(t) − D(t)`, where `B` is the therapy pressure and `D` the relief.

Drops for a therapy pressure `B` (first + second), linear between the listed values:

| B (cmH2O) | ≤ 5 | 6 | 7 | 8 | 9 | ≥ 10 |
|---|---|---|---|---|---|---|
| first + second | 0 + 0 | 1 + 0 | 1 + 1 | 2 + 1 | 2 + 2 | 2 + 3 |

The total is never more than `min(5, B − 5)`, so the target never goes below 5 cmH2O.

Stages within a breath (`a` = first drop, `b` = second drop, `s(x) = x²(3 − 2x)` for x in 0..1):

| Stage | Entered when | Relief D |
|---|---|---|
| base | start; breathing lost; recovery finished | 0 |
| first drop | inspiration begins | `a · s(t / 0.20 s)` |
| second drop | the inspiratory flow has fallen to 85 % of its maximum (not before 0.18 s) | `a + b · s(t / 0.30 s)` |
| early expiration | expiration begins | held |
| recovery | the expiratory flow peak is past and 50 % of the predicted expiration time has gone | `D · (1 − s(t / duration))` |

The recovery nominally lasts 36 % of the predicted expiration time (from 50 % to 86 %), at least
0.16 s, times a scale between 0.5 and 1.5 that is adjusted at each new inspiration from how early
or late the previous recovery ended (`scale += 0.25 · (margin − 0.14 s)`).

Breath tracking is done on the flow alone: inspiration begins when the flow rises above
1.3 L/min, expiration when it falls below −1.3 L/min, each phase lasting at least 0.28 s; with no
flow beyond ±1.3 L/min for 2.7 s the breathing counts as lost and the relief is dropped. The
expiration time is predicted from the past ones (start value 2.5 s, valid samples 0.35 to 10 s,
smoothing 0.30).

## 4. What the patched firmware does

- The method-table entry `0x080F93D0` points at `kp_pressure_final`. It first calls the factory
  routine `0x080BC992`, unchanged, which computes the command as in section 3.1.
- If the running mode is not 1 or 2, it returns. No setting is read and nothing else is written.
- In modes 1 and 2 it reads the KPAP setting; if it is not On, it returns. Then it reads the Mode
  setting; if it is not CPAP (0) or AutoSet (1), it returns. (APAP and AutoSet for Her also run as
  mode 2; they are excluded here.)
- Otherwise it runs one pass of the breath tracker and of the comfort layer on the patient flow
  (float `0x25`) with the therapy pressure (float `0x2D`) as `B`, and subtracts the relief from the
  command (float `0x2A`):
  - only if the factory command is above 5 cmH2O;
  - the result is not allowed below 5 cmH2O;
  - the relief is never negative, so the command is never above the factory command.
- Nothing accumulates: the factory routine recomputes the command from its inputs on every pass,
  and the layer writes only the command and its own three state words.
- The setting acts at once. When it is switched on, or therapy starts, the state starts from
  "base" and the first relief comes with the next detected inspiration.
- A factory expiratory relief (EPR) keeps working: it is part of the factory command. With both
  on, the two reliefs add during early expiration, limited by the 5 cmH2O floor.
- During a ramp the therapy pressure is the ramp pressure, so the relief grows with it and is zero
  up to 5 cmH2O.

The KPAP item is an ordinary option item of variable RXM (`0x023D`), one of the reminder variables
that airbreak-plus reclaims; it is a member of the persistent group of those variables, so the
choice is stored. Value 0 is Off and is the default.

## 5. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x0800894A` | 1 | `var_name_string` | `de` | `7d` |
| `0x08008954` | 2 | `var_option_strings` | `de00` | `3e01` |
| `0x08020994` | 28 | `string_125_pointers` | `2099010828990108349901083c990108449901084899010850990108` | `7bff030876ff030871ff03086cff030867ff030862ff03085dff0308` |
| `0x0803F400` | 1692 | `payload_code` | `ff` × 1692 | `payload/kpap_code.bin` |
| `0x0803FF5D` | 35 | `texts` | `ff` × 35 | `UTF-8 text / section 5.2` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `50` |
| `0x08062414` | 4 | `hook_mask_item` | `9cf008ff` | `ddf728fb` |
| `0x080637C6` | 8 | `menu_registry_record` | `ffffffffffffffff` | `7f003d0203000000` |
| `0x080F93D0` | 4 | `pressure_final_pointer` | `93c90b08` | `3df40308` |

Plus the checksums of the two blocks that change (section 7). In total 1758 bytes differ, 4 of
them checksum bytes.

### 5.1 `0x0800894A`, `0x08008954` — the variable

The descriptor of RXM is the 20-byte record at `0x08008944`. Before:

```
08008944  07 00 00 00 08 01 de 00 00 02 00 00 03 00 00 00 de 00 00 00
```

Offset 4 is the link to the persistent group, offset 6 the name string, offset 8 the default,
offset 9 the number of options, offset 0x0C the mask of allowed options, offset 0x10 the string of
the first option. String 222 (`de 00`) is an empty string. After:

```
0800894A  7d 00
08008954  3e 01 00 00
```

Name string 125 (`0x7D`); option strings from 318 (`0x13E`), the factory pair Off (318) and On
(319) that Airplane Mode and the other On / Off settings show, in every language. The default (0 =
Off), the group link, the number of options and the mask are not changed.

### 5.2 `0x08020994`, `0x0803FF5D` — the name

String 125 was a label of the Reminders feature ("Recur"), which the base image no longer uses;
the build checks that nothing refers to it (the name, units and option strings of every variable
descriptor, and configuration table 5). Its seven language pointers (raw entries 945 to 951 of the
table of text pointers, at `0x08020994`–`0x080209AF`) are redirected to seven new NUL-terminated
texts, all "KPAP", written in erased flash at the top of the configuration block
(`0x0803FF5D`–`0x0803FF7F`). The old texts are left where they were. The maximum length recorded
for string 125 (6) already allows the new name.

```
0803FF5D  4b 50 41 50 00
0803FF7B  4b 50 41 50 00
```

The name is the same in the seven languages (English, French, German, Italian, Spanish,
Portuguese, Dutch); Off and On are the factory words of each language.

### 5.3 `0x08061FBA` — list capacity

```
08061FBA  4f 22        movs    r2, #0x4f        ->   08061FBA  50 22        movs    r2, #0x50
```

The Settings list is created with a fixed capacity; the base image uses 78 of its 79 slots. One
slot is added for the new item.

### 5.4 `0x08062414` — the menu hook

```
08062410  01 00        movs    r1, r0              the Mask item
08062412  20 00        movs    r0, r4              the Settings list
08062414  9c f0 08 ff  bl      #0x80ff228       ->   08062414  dd f7 28 fb  bl      #0x803fa68
```

`kp_menu_hook` (`0x0803FA68`) appends the KPAP item and then jumps to the previous target of the
call with the same arguments, so Mask and everything after it are appended as before, one position
later. The calling code is otherwise untouched.

### 5.5 `0x080637C6` — the menu registry

```
before  ff ff ff ff ff ff ff ff
after   7f 00 3d 02 03 00 00 00
```

The new record takes the place of the registry terminator; the next erased record becomes the
terminator. Container `0x7F` matches no menu section, so the framework does not append the item
itself (the hook does); flags 0 mean an option item; `0x023D` is the variable; the mode mask
`0x00000003` is bit 0 (CPAP) and bit 1 (AutoSet). The framework's mode-change handler sets the
visibility of the variable from this mask, which hides the item in every other mode.

### 5.6 `0x080F93D0` — the pressure routine

```
080F93D0  93 c9 0b 08                              ->   080F93D0  3d f4 03 08
```

The method-table entry of the final-pressure module: `0x080BC993` (the factory routine, Thumb
address) becomes `0x0803F43D` (`kp_pressure_final`). The factory routine itself is not modified
and is called by the new one on every pass.

## 6. The payload

`payload/kpap_code.bin` is 1692 bytes at `0x0803F400`–`0x0803FA9B`.

| Address | Symbol | Content |
|---|---|---|
| `0x0803F400` | `smoothstep` | `x²(3 − 2x)` clamped to 0..1 |
| `0x0803F43C` | `kp_pressure_final` | the method; the tracker and the layer (`kp_step`, `two_drops`) are inlined in it |
| `0x0803FA68` | `kp_menu_hook` | the menu hook |
| `0x0803FA90` | `table` | the drop schedule, 12 bytes |

### 6.1 Where it is

As for the *Auto Light* package (its README, section 6.1): the flash that the earlier packages use
for code below the airbreak-plus payload area is full, and the other erased runs of the code block
are reserved or belong to other packages. The code is in the part of the configuration block that
is erased in the factory image, `0x0803F400`–`0x0803FBFF` (2048 bytes kept, 1692 used), below the
Auto Light code (`0x0803FC00`) and the texts. The airbreak-plus payload area was therefore not
needed.

### 6.2 `kp_pressure_final`

```
0803F43C  2d e9 f0 4f  push.w  {r4, r5, r6, r7, r8, sb, sl, fp, lr}
0803F440  a8 4c        ldr     r4, [pc, #0x2a0]    0x2000E750, the integer table
0803F442  85 b0        sub     sp, #0x14
0803F444  7d f0 a5 fa  bl      #0x80bc992          the factory routine: forms the command
0803F448  d4 f8 bc 31  ldr.w   r3, [r4, #0x1bc]    integer 0x6F, running mode
0803F44C  01 3b        subs    r3, #1
0803F44E  01 2b        cmp     r3, #1
0803F450  00 f2 bb 82  bhi.w   #0x803f9ca          not mode 1 or 2: return
0803F454  40 f2 3d 20  movw    r0, #0x23d
0803F458  27 f0 b5 fd  bl      #0x8066fc6          KPAP setting
0803F45C  01 28        cmp     r0, #1
0803F45E  81 46        mov     sb, r0
0803F460  40 f0 b3 82  bne.w   #0x803f9ca          not On: return
0803F464  40 f2 0d 20  movw    r0, #0x20d
0803F468  27 f0 ad fd  bl      #0x8066fc6          Mode setting
0803F46C  01 28        cmp     r0, #1
0803F46E  00 f2 ac 82  bhi.w   #0x803f9ca          not CPAP or AutoSet: return
```

What follows, to `0x0803F9CA`, is one pass of the tracker and of the layer and the subtraction
from the command; `payload/kpap.lst` has the full listing and `src/kpap.c` the source, which is
the readable form.

### 6.3 State

The state has to survive from pass to pass, and the payload has no RAM of its own. It is packed
into three words of the therapy variable tables that no firmware code reads (searched in the base
image and in v22: no call of the table accessors with these indices, and zero in 22 RAM copies
taken in eleven modes): integers `0x08` and `0x41` and float `0x21`.

| Word | Bits | Content |
|---|---|---|
| integer `0x08` | 0–10 | pass counter when last run (to see a gap) |
| | 11–20 | passes since the phase began |
| | 21–22 | phase: 0 unknown, 1 inspiration, 2 expiration |
| | 23–25 | stage: 0 base, 1 first drop, 2 second drop, 3 early expiration, 4 recovery |
| | 26 | flow peak of the phase seen |
| | 27–31 | passes since the inspiratory peak, plus 1 (0 = no peak) |
| integer `0x41` | 0–12 | largest flow of the phase, 1/64 L/min |
| | 13–21 | passes without flow beyond the threshold |
| | 22–31 | predicted expiration time, passes |
| float `0x21` | 0–9 | passes since the recovery began |
| | 10–19 | recovery duration, passes (0 = none yet) |
| | 20–31 | duration scale, 0.5 + n / 4095 |

The state starts again when more than 50 passes (0.5 s) went by without a call, or when the words
do not hold a valid state.

The *Ramp Auto* package uses the same three words, in running modes 4, 5, 6 and 9 only; this layer
uses them in modes 1 and 2 only. Each restarts its state when it finds something else in them.

### 6.4 Differences from the reference model

- The expiration-time predictor keeps no history: each valid expiration time is blended in with
  the smoothing factor 0.30. The reference first takes the median of the last seven. The two are
  the same for regular breathing; the reference with a history of one sample is what section 8.1
  compares with.
- The predicted inspiration time is not kept (the relief does not use it).
- The relief at the start of the recovery is recomputed from the drops and the peak timing instead
  of being stored in cmH2O.
- Times are counted in passes of 10 ms; the flow maximum is kept in 1/64 L/min.
- The relief is subtracted from the final command, after the factory ceiling and relief term, and
  not from the therapy pressure; the 5 cmH2O floor is applied to the result.

### 6.5 `kp_menu_hook`

```
0803FA68  38 b5        push    {r3, r4, r5, lr}
0803FA6A  04 46        mov     r4, r0              list
0803FA6C  0d 46        mov     r5, r1              Mask item
0803FA6E  40 f2 3d 20  movw    r0, #0x23d          RXM
0803FA72  00 21        movs    r1, #0
0803FA74  26 f0 6e f9  bl      #0x8065d54          create the option item
0803FA78  01 46        mov     r1, r0
0803FA7A  10 b1        cbz     r0, #0x803fa82
0803FA7C  20 46        mov     r0, r4
0803FA7E  25 f0 05 fa  bl      #0x8064e8c          append it
0803FA82  29 46        mov     r1, r5
0803FA84  20 46        mov     r0, r4
0803FA86  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803FA8A  bf f0 cd bb  b.w     #0x80ff228          previous target of the hooked call
```

### 6.6 Firmware functions and data used

| Address | Name | Use |
|---|---|---|
| `0x080BC992` | `pressure_limit_max_difference` | the factory routine, called first on every pass |
| `0x08066FC6` | `variable_get_by_id` | reads the KPAP and Mode settings (modes 1 and 2 only) |
| `0x08065D54` | (item bound to an option variable) | creates the KPAP item |
| `0x08064E8C` | `scrollbar_add_item` | appends it |
| `0x2000E750` | therapy integer table | mode, pass counter, two state words |
| `0x2000E948` | therapy float table | flow, therapy pressure, command, one state word |

## 7. Checksums

| Block | Range | Checksum at | Before → after |
|---|---|---|---|
| Configuration | `0x08004000`–`0x0803FFFF` | `0x0803FFFE` | `dbb8` → `0701` |
| Code | `0x08040000`–`0x080FFFFF` | `0x080FFFFE` | `54fa` → `4aa5` |

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 The pressure routine with the patch, in Unicorn, against the reference model

```
python tools/unit_test_kpap.py <unpatched image> <patched image>
```

The two images are run side by side with the same inputs, one pass per 10 ms: the test writes the
pass counter, the patient flow, the therapy pressure, the relief term, the ceiling and the running
mode to the therapy variables and calls the routine that `0x080F93D0` points at, as the firmware
does. In the unpatched image that is the factory routine; in the patched image the injected code,
which calls the factory routine itself. Only `variable_get_by_id` is replaced, by a stand-in that
answers the two settings. "Relief" is the command of the unpatched image minus the command of the
patched image. The reference is the study's `KPAPComfort` (the two files in `tools/ref/paplab`,
unchanged) with a predictor history of one sample, fed the same flow and therapy pressure.

KPAP On, 18000 passes (180 s) each:

| Scenario | Largest relief | Largest difference from the reference |
|---|---|---|
| CPAP 10 cmH2O, the study's regular breathing signal | 5.000 | 0.040 cmH2O |
| CPAP 7.5 cmH2O | 2.500 | 0.020 |
| CPAP 6.0 cmH2O | 1.000 | 0.008 |
| AutoSet, therapy pressure rising from 6 to 14 cmH2O | 5.000 | 0.024 |
| AutoSet 12 cmH2O, the study's signal with two periods of low flow | 5.000 | 0.113 |
| AutoSet 11 cmH2O, irregular breathing (random times and amplitudes) | 5.000 | 0.134 |
| CPAP 10, state words holding another feature's data at the start | 5.000 | 0.040 |
| CPAP 7 cmH2O with a factory relief term of −3 in expiration | 2.000 | lowest command 4.000, the factory one |

In every scenario the relief was never negative, never above `min(5, B − 5)`, and the command
never below 5 cmH2O except where the factory command already was. At 5.0 and at 4.0 cmH2O the
command equalled the factory command on all 18000 passes.

Controls, 6000 passes each; the command equalled the factory command on every pass and the three
state words were never written:

| Control | Settings read |
|---|---|
| KPAP Off, CPAP | KPAP only |
| KPAP Off, AutoSet | KPAP only |
| KPAP On, Mode APAP (running mode 2) | KPAP and Mode |
| KPAP On, Mode AutoSet for Her (running mode 2) | KPAP and Mode |
| KPAP On, running modes 3, 4, 6, 8, 9 and 0 | none |

The same results, line for line, for the base pair (base, base + KPAP) and for the v22 / v23 pair.

### 8.2 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses. The emulator has no patient: the flow stays at zero, so it cannot show the relief. It
shows the menu, and that the patched pressure routine runs inside the whole firmware.

**Menu.** Clinical menu → Settings → Mode set to the mode of the row, then the dial moved down the
Therapy section:

| Image | Mode | Rows after Mode | Screenshot |
|---|---|---|---|
| v22 (no patch) | AutoSet | Max Pressure, Min Pressure, Mask | `00` |
| v23 | AutoSet | Max Pressure, Min Pressure, **KPAP Off**, Mask | `01`, `02` |
| v23, item opened | AutoSet | page "KPAP" with Cancel, Off (selected), On | `03`, `04` |
| v23, On chosen | AutoSet | the list shows KPAP On | `05` |
| v22 (no patch) | CPAP | Set Pressure, Mask | `06` |
| v23 | CPAP | Set Pressure, **KPAP Off**, Mask; On after choosing it | `07`, `08` |
| v23 | APAP | Max Pressure, Min Pressure, Mask (no KPAP item) | `09` |
| base (no patch) | AutoSet, CPAP | as v22 | `10`, `12` |
| base + KPAP | AutoSet, CPAP | as v23 | `11`, `13` |
| v23 | S | ..., Trigger, Cycle, Mask (no KPAP item) | `14` |
| v23 | ASV | EPAP, Min PS, Max PS, Mask (no KPAP item) | `15` |

**The routine inside the firmware.** v23, Mode AutoSet, KPAP set to On from the menu, therapy
started with the power key, 600 M instructions of therapy (screenshot `16`):

- `0x080BC992` (factory routine) was executed 340 times and `kp_pressure_final` 340 times: the
  entry is called on every pass and calls the factory routine every time.
- RAM at the end: running mode 2; therapy pressure 3.40 cmH2O (the ramp was at its start), no
  relief (the pressure is below 5 cmH2O and there is no flow); the state words hold the start
  state (phase unknown, stage base, predicted expiration time 2.5 s, scale 1.0) and the pass
  counter of the last pass, so the layer ran up to the last pass.
- No fault in any run.

**The clock.** A separate run on the base image logged every write to integer `0x00` and every
call of `0x080BC992`: the counter is incremented by one every 1.68 M instructions, from start-up
on, and during therapy the routine is called at the same interval. One count of integer `0x00` is
therefore one pass of the routine (10 ms on the device according to airbreak-plus), which is the
time unit the layer uses.

| Screenshot | What it shows |
|---|---|
| `00_v22_AutoSet_Settings_without_the_patch.png` | v22, AutoSet: Min Pressure is followed by Mask |
| `01_v23_AutoSet_Settings_KPAP_Off.png` | v23, AutoSet: KPAP Off between Min Pressure and Mask |
| `02_v23_AutoSet_KPAP_item_selected.png` | v23: the item selected |
| `03_v23_KPAP_option_page.png` | v23: the option page, Off selected |
| `04_v23_KPAP_option_page_On_highlighted.png` | v23: the dial moved to On |
| `05_v23_AutoSet_Settings_KPAP_On.png` | v23, AutoSet: KPAP On |
| `06_v22_CPAP_Settings_without_the_patch.png` | v22, CPAP: Set Pressure is followed by Mask |
| `07_v23_CPAP_Settings_KPAP_Off.png` | v23, CPAP: KPAP Off between Set Pressure and Mask |
| `08_v23_CPAP_Settings_KPAP_On.png` | v23, CPAP: KPAP On |
| `09_v23_APAP_Settings_no_KPAP_item.png` | v23, APAP: no item |
| `10_base_AutoSet_Settings_without_the_patch.png` | Base image, AutoSet: no item |
| `11_base_patched_AutoSet_Settings_KPAP_Off.png` | Base + KPAP, AutoSet: the item |
| `12_base_CPAP_Settings_without_the_patch.png` | Base image, CPAP: no item |
| `13_base_patched_CPAP_Settings_KPAP_Off.png` | Base + KPAP, CPAP: the item |
| `14_v23_S_Settings_no_KPAP_item_before_Mask.png` | v23, S: Cycle is followed by Mask |
| `15_v23_ASV_Settings_no_KPAP_item.png` | v23, ASV: Max PS is followed by Mask |
| `16_v23_AutoSet_KPAP_On_therapy_running.png` | v23, AutoSet, KPAP On: therapy running |

### 8.3 Package checks

- `apply_patch.py`: each variant applied to its input gives the output image byte for byte, and
  `--revert` gives the input back.
- `src/build_payload.py`: the payload rebuilt from `src/kpap.c` is identical to
  `payload/kpap_code.bin` in both variants, and the hook instruction and the method-table pointer
  computed from the symbol addresses equal those in each `patch.json`.
- `tools/check_stack.py`: for each variant it finds the chain of packages behind the input image
  by SHA-1 (down to the stock image) and checks that no region of this patch touches an injected
  block of any of them, that nothing of this patch lies in the airbreak-plus payload area, in the
  other airbreak-plus code caves for 0401 or in the ranges reserved for the other packages, that
  the code and the text replace erased flash only, and that the hook instruction branches into the
  injected code. Result: OK for both variants. It lists the sites that an earlier package also
  wrote: two bytes of the RXM descriptor (cleared by the base package when it reclaimed the
  variable), the list capacity, the Mask call, and the registry area (all of them sites that the
  base package set up and that later menu packages extend one after the other).
- `tools/check_readme.py`: the addresses and bytes quoted in this file match the images.

### 8.4 Not tested

- A real device and a real patient. Nothing was flashed. What section 8.1 shows is that the
  firmware code computes the same pressure command as the study's model for the same flow signal.
  It does not show what that pressure does to a patient, to the leak estimate, or to the AutoSet
  algorithm, which will see the flow that results from the lower inspiratory pressure.
- The flow signal of the device. The tests feed a synthetic flow to float `0x25`. That this
  variable is the leak-corrected patient flow in CPAP and AutoSet, positive in inspiration, comes
  from airbreak-plus and from this project's earlier use of it in other modes; it was not measured
  in these two modes.
- The response of the blower to the faster pressure changes (up to 2 cmH2O in 0.2 s and 3 cmH2O
  in 0.3 s).
- That the setting survives a power cycle (the emulator has no settings storage).

## 9. Notes

- The parameters are those of the study and, except for the drop schedule and the floor, are the
  study's own assumptions. They were not tuned here.
- The item is hidden outside CPAP and AutoSet, but the stored value stays. The code checks the
  Mode setting on every pass, so a value left On has no effect in APAP, AutoSet for Her or any
  other mode.
- airbreak-plus takes RXM into its pool for custom settings and, in its current documentation,
  assigns it to a feature that the base image does not have (ASV Sens of Custom VAuto). An image
  built with that feature would conflict with this patch. The same holds for the method-table
  entry `0x080F93D0`, which airbreak-plus uses for its VAuto wrapper and for another Auto EPAP
  implementation; neither is installed in the images of this project.
- The payload is in the configuration block, not in the code block (section 6.1); the note in the
  Auto Light README (section 9) applies here too.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (built with GCC 12.2, `-Os`, hard float). It
compiles `src/kpap.c` at `0x0803F400` once per variant and compares the result with the stored
payload and with the hook and pointer bytes of each `patch.json`.

## 11. The v22 variant (`from_v22/`)

| What | Base variant | v22 variant |
|---|---|---|
| Previous target of the Mask call | `0x080FF228` (airbreak-plus's therapy-section hook) | `0x0805FB54` (`roof_menu_hook` of Roof 12cmH2O) |
| Call bytes before | `9cf008ff` | `fdf79efb` |
| List capacity | 79 → 80 | 80 → 81 |
| Registry record | `0x080637C6` | `0x080637CE` (after the Roof 12cmH2O record) |
| Text | `0x0803FF5D`–`0x0803FF7F` | `0x0803FD5A`–`0x0803FD7C` (below the texts of the earlier packages) |
| Payload | ends with `b.w 0x080FF228` (SHA-1 `05549605…`) | ends with `b.w 0x0805FB54` (SHA-1 `fced11fc…`) |
| Checksums, configuration / code | see section 7 | `06ec` before, `0df2` after / `613b` before, `7524` after |

In v22 the Mask call goes to the Roof 12cmH2O hook, which appends its own item (visible in AutoSet
for Her only) and passes on. `kp_menu_hook` appends the KPAP item first and then jumps there, so in
CPAP and AutoSet the KPAP item is the one right before Mask. No code of the earlier packages is
changed. Everything else (variable, name, pointer, payload address) is the same.

## 12. Every address of the KPAP feature

| Address | What |
|---|---|
| `0x08008944` | Descriptor of RXM (variable `0x023D`): name at `+0x06`, option strings at `+0x10` |
| `0x08020994` | Raw text pointers of string 125 (7) |
| `0x0803F400` | `smoothstep` (payload) |
| `0x0803F43C` | `kp_pressure_final` (payload) |
| `0x0803FA68` | `kp_menu_hook` (payload) |
| `0x0803FA90` | drop schedule (payload) |
| `0x0803FF5D` | New text (base variant; `0x0803FD5A` in the v22 variant) |
| `0x08061FBA` | Capacity of the clinical Settings list |
| `0x08062414` | Call that appends the Mask item, now `bl kp_menu_hook` |
| `0x0806377E` | Start of the airbreak-plus menu registry |
| `0x080637C6` | New registry record (base variant; `0x080637CE` in the v22 variant) |
| `0x08064E8C` | `scrollbar_add_item` |
| `0x08065D54` | Creates an item bound to an option variable |
| `0x08066FC6` | `variable_get_by_id` |
| `0x080A082A` | Address of a therapy float variable (used by the factory routine) |
| `0x080BC920` | Routine of the same module that sets it active (`motor_command_shutdown` in airbreak-plus), not changed |
| `0x080BC992` | Factory per-pass routine of that module (`pressure_limit_max_difference`) |
| `0x080F93B8` | Method table of that module |
| `0x080F93D0` | Its per-pass entry, now `kp_pressure_final` |
| `0x2000E750` | Therapy integer variables (RAM) |
| `0x2000E948` | Therapy float variables (RAM) |
| `0x20017E90` | Object of the final-pressure module (RAM) |
