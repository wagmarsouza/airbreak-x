# APAP Löwenstein (Löwenstein pressure response and softPAP in Mode APAP) for SX567-0401 ASV

## Revision 2026-12-12: softPAP 3 follows the breath, the SD card pressure line, softPAP against KPAP

This revision replaces the builds of 2026-11-22. `patch.json`, `payload/`, `src/` and `tools/` of the three variants
are those of this revision. The pressure law (the step tables and the rules of the revisions below) is unchanged.

### What changed

1. **The inspiratory increase of softPAP 3 follows the inspiratory flow (2026-11-29).** On the prisma the increase
   of level 3 is held 0.8 s and then falls, whatever the breath does. Here it is a support of the breath: it comes
   with the inspiration and leaves with it (with a long inspiration of 3.2 s the increase is still there at 1.6 s
   and at 2.2 s, where the earlier build was already falling from 0.8 s on). Size (1 hPa), the depths of the
   expiratory relief of the three levels and everything else of softPAP mirror the prisma as before. The raised
   pressure never passes 21 cmH2O. `lw_softpap` grew and moved to a third block of factory-erased flash,
   `0x08023000`–`0x080234CB`.
2. **The pressure line of the SD card goes up only while that increase acts (2026-11-29).** The card record routine
   (`0x080D06F8`) asks for the address of the therapy pressure (float variable 0x2D) with the call at `0x080D0726`;
   that call now goes to `lw_card_pressure`, which gives the same variable in every case but one: in Mode APAP, with
   softPAP On at level 3, while inspiration is recognised and the relief term is above zero, it gives the pressure
   of the moment (therapy pressure + the increase of this pass). Variable 0x2D itself is not touched and nothing of
   the therapy reads the value given to the card. The expiratory line (float variable 0x91) is, as since
   2026-11-22, the lowest pressure softPAP reaches in a breath, and the therapy pressure during a pause.
3. **softPAP and KPAP never act together in Mode APAP, and the last setting wins (2026-12-08).** softPAP 3 raises
   the pressure in inspiration and KPAP lowers it in the same inspiration, and each reads the flow the other
   causes. On an image that has the KairosPAP package, once KPAP is offered in Mode APAP (the *APAP F&P* package
   does that; until then nothing of this acts):
   * storing **KPAP On** puts **softPAP** at Off: the softPAP row shows Off as soon as the list is refreshed and the
     softPAP Level row hides;
   * storing **softPAP On** puts **KPAP** at Off;
   * if both are found On without either row having been stored, KPAP stays, softPAP goes to Off the next time the
     Settings list is shown, and until then softPAP gives nothing.
   No row is locked. "KPAP is offered in Mode APAP" is read from the Mode mask of the KPAP row's record in the menu
   registry. Only the variant `from_v23h` carries this rule (its input has the KairosPAP package): there the softPAP
   row gets a copy of the factory method table `0x080F2BB0` with the entries 12 (refresh) and 29 (store) replaced.

### Input images, and what this patch needs from airbreak-plus

No variant can be applied to a factory image; `apply_patch.py` refuses any input whose SHA-1 is not the expected
one. From a factory image the shortest path is:

| Step | SHA-1 |
|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | `ab50faab25952420a207082d8a317325155accf2` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the option set that produces it. What this patch uses of it:

| From airbreak-plus | Used here for |
|---|---|
| `patch-custom-settings`: the custom-menu registry (records of 8 bytes from `0x0806377E`) | three new records show the rows APAP, softPAP and softPAP Level only in Mode APAP |
| `patch-custom-settings`: the reclaimed Reminder option variables | the three settings are stored in RPO (`0x0239`), RPH (`0x023A`) and RPW (`0x023B`) |
| `patch-custom-settings`: the hook at the Mask call of the Settings list (`0x08062414`) | the APAP row is appended there and the routine that was there is then called |
| the Mode entry "APAP" of the base image (Mode setting 2, a copy of AutoSet) | the mode this patch gives its own behaviour to |

Note that airbreak-plus has since assigned RPO, RPH and RPW to features of its own (Custom VAuto and the ASV backup
rate control): this patch and those features cannot be on the same image. A factory image patched with a smaller
airbreak-plus option set was not tried. All the other routines called are factory code of SX567-0401.

### Changes to the image in this revision

26 regions in each variant: 4129 bytes in `.` and `from_v22h/`, 4421 in `from_v23h/`. New since 2026-11-22: the third
code block and the hook in the card record routine.

| Address | Bytes | Region | Before | After |
|---|---|---|---|---|
| `0x08023000` | 1228 | `payload_third_area` | erased flash | `payload/apaplow_third_area.bin` (**new**) |
| `0x0803BA00` | 676 (680 in `from_v23h`) | `payload_second_area` | erased flash | `payload/apaplow_second_area.bin` |
| `0x0803E000` | 1636 (1924 in `from_v23h`) | `payload_code` | erased flash | `payload/apaplow_code.bin` |
| `0x080D0726` | 4 | `hook_card_pressure` | `d0f780f8` = `bl 0x080A082A` | `bl lw_card_pressure` (**new**) |
| `0x080F886C` | 4 | `step_epr` | the factory routine, or `kp_epr_step` of KairosPAP | `81ba0308` = `lw_epr_record` |

The other 21 regions (descriptors, visibility table, strings, list capacity, the three menu hooks, registry
records, three method pointers) are those of section 6, with the bytes of this build in `patch.json`.

| Variant | Input → output | Output SHA-1 |
|---|---|---|
| `.` | base → base + APAP Löwenstein | `ab50faab25952420a207082d8a317325155accf2` |
| `from_v22h/` | v22h `08131c45…` → **v24** | `0b60ea0639f913ac2293a45c5c46959a08b36d78` |
| `from_v23h/` | v23h `7f4367e6…` → **v25** | `38799a16e40b6aba6e1b0ef055af209bd3c292f0` |

(v23h changed because the KairosPAP package before it was revised; v22h did not.)

### What was run on this revision

* `apply_patch.py`: apply and revert give the output and the input image of each variant, byte for byte.
* `src/build_payload.py`: the three blocks of each variant rebuilt from `src/apaplow.c` equal the stored ones; the
  four hook instructions and the four method pointers equal `patch.json`.
* `tools/check_stack.py`: no injected byte shared with any package of the chain behind each variant.
* `tools/unit_test_apaplow.py` (Unicorn) on the three output images: ALL OK.
* softPAP 3 end to end, in Unicorn with the factory EPR routine and the factory final-pressure routine running, on
  the images that follow this one in the author's chain: at 7, 10, 13 and 16 hPa the command is the therapy pressure
  + 1 hPa in inspiration, minus the depth of the level at the start of expiration, and the therapy pressure at its
  end; with a lung in the loop at three breathing patterns the increase is there during 71 to 76 % of the time the
  patient draws air and one inspiration is seen per breath. 15 of 15 checks.
* The SD card lines, same conditions: 18 of 18 checks (expiratory line at the lowest pressure of the breath while
  breathing and at the therapy pressure in a pause; pressure line up only while the increase of level 3 acts, never
  above 21 cmH2O).
* The rule of point 3, same conditions: with KPAP On, softPAP On (levels 1, 2, 3) and softPAP Off give the same
  command, relief term and card line on every pass; with KPAP Off softPAP acts as in the previous build on every
  pass; the row routines store what the rule says and nothing else. On v25 itself (KPAP not yet offered in Mode
  APAP) the test shows that nothing changes: 88 of 88 checks.
* In the emulator, without a window, on an image of the author's own build that carries every later package (and
  one step that is not part of this collection): in Mode APAP, softPAP On shows the softPAP Level row; storing KPAP
  On puts softPAP at Off and hides that row; storing softPAP On again puts KPAP at Off.
* The scripts of the last four points use the test harness of another package and are not part of this folder.
  `tools/check_readme.py` does not pass on this file: it also checks the byte listings written for earlier builds.

Not tested: any device. Nothing here shows what pressure a device delivers. The behaviour is a reconstruction from
a Löwenstein firmware file and from recordings of one prisma 20A; it is not the proprietary algorithm.

> **State of this document.** Everything below this section was written for the builds of 2026-11-22 and earlier.
> Where it gives the SHA-1 of an output image, checksums, region counts, sizes or byte listings of the payload, or
> describes the inspiratory increase of level 3 as held for a fixed time, this section is the one that holds.

## Revision 2026-11-22 c: three more rules of the dYn law, read from the device's decisions

The law of revision b was scored decision by decision against the card of a prisma 20A, with the model's pressure put
back on the device's after every move so that one wrong decision does not spoil the next ones. The wrong decisions
that were left pointed at three rules; each was then tested over whole nights with the choice made on the other nights.

* **Wait after a strong event or step.** Four quiet epochs before the first step down, or three when the pressure
  after the first strong step of the epoch is in the top quarter of the range (was: by the quarter the rise started
  from, 4 4 3 3). The medium and mild steps keep the rule of revision b (3 3 2 2 and 2 2 1 1).
* **Snore step (dYn).** It comes about 3.5 s after the sixth snoring breath of the epoch (in the code: on the third
  1.28 s tick, 2.56 to 3.84 s later). When the epoch ends first it is not taken: the epoch is answered as moderate
  snoring, with the medium step alone. Revision b took the strong step at once and the device's eight such epochs
  got two steps instead of one.
* **The 46 s wait.** A snore step now starts the same wait as an apnea or hypopnea step, so an obstructive event
  right after it is not answered again; and an apnea or hypopnea step takes the place of a snore step on its way.
* A fourth candidate (an epoch with flow limitation and a zero step counting as quiet) made the nights worse and is
  not in the code.

**Conformity over whole nights** (model fed with the device's own classification, seconds within 0.49 hPa of the
device's target pressure; 21 dYn nights, 90.1 h; the rule set was picked among 17 on the other nights and applied to
the night left out, and all 21 picks were these three rules):

| | revision a | revision b | this revision |
|---|---|---|---|
| dYn, within 0.49 hPa | 91.2 % | 94.2 % | **98.6 %** |
| dYn, exactly equal | 62.5 % | 76.3 % | 88.2 % |
| Std (one night, 4.2 h, never used to pick) | 98.1 % | 99.6 % | 99.6 % |

The two worst nights are at 94.4 % and 94.5 %, every other night at 95 % or more. The timing as coded (third 1.28 s
tick) gives the same 98.6 %. What is left, by experiment: the epoch grid rebuilt from the card costs nothing in time;
with the device's steps down given the model reaches 98.7 %, with its rises given 98.9 %. All of this is the LAW fed
with the device's own classification of each epoch: the detection of snoring, flow limitation and events on the
ResMed side is the factory's and cannot be compared on this card.

softPAP is unchanged from revision b. Level 2 over the whole night (4.2 h): 93.5 % of the pressure samples within
0.49 hPa with the package's own phase detection, 95.0 % with the phase the device recorded (level 3: 95.4 % and
96.2 %). Level 1 has no recorded night.

**Code.** First area 2536 bytes at 0x0803E000-0x0803E9E7: `lw_flat_step` 0x0803E000 (pressure law), `lw_epr_step`
0x0803E4A4 (softPAP), `lw_level_vtable` 0x0803E8F4. Second area 676 bytes at 0x0803BA00-0x0803BCA3: `lw_snore_step`
0x0803BA00, `lw_apnea_step` 0x0803BA64, `lw_epr_record` 0x0803BA80, `add_row` 0x0803BB50, `lw_hook_mask` 0x0803BB84,
`lw_hook_epr` 0x0803BBA0, `lw_hook_eprlevel` 0x0803BBBC where they were; moved to its end so that the first area
still stops before the PCV package: `quarter` 0x0803BBD8, `step_up` 0x0803BC38, `lw_active` 0x0803BC64,
`level_update_visible` 0x0803BC76. State word w2: bits 29-30 count the 1.28 s ticks left for a snore step on its way,
bit 31 says a strong step has been taken in this epoch. `patch.json`: 24 regions, 3797 bytes in the three variants.

| Variant | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| `.` | `60d7846b...` | `416343ed9696ae6786d1188637f324308b890524` |
| `from_v22h` (-> v24) | `08131c45...` | `04714e20d4df5f52123cffa52c4f4acef035ad0b` |
| `from_v23h` (-> v25) | `2542f7dc...` | `56f53fb6f8bd3ff663922389d32f5cf2f983f113` |

**Tested** on the final image of the chain only (v27, `c0c7c30a...`), in Unicorn: `unit_test_apaplow.py` 40 checks, all
ok, the code equal to the reference model on every pass. Not run: the emulator, any device.

> **State of this document.** This section is the newest and describes the files of the package as they are now;
> the sections below it were written for earlier builds. Where they give the SHA-1 of an output image, its
> checksums, byte counts, or the address or byte listing of a routine named here as changed or moved, the numbers
> of this section are the ones that hold. `src/build_payload.py` and `tools/check_stack.py` pass on every variant.


## Revision 2026-11-22 b: decrease rule read from the device, breathing phase of softPAP

Two changes to the algorithm, each one measured against the card of a prisma 20A before it went into the code.

**1. When the pressure comes down.** The 823 steps down of 22 nights were tabulated against what came before them.

* First step down after a rise: the number of quiet epochs is the cadence of the quarter of the pressure range the
  rise STARTED from (2, 2, 1, 1) plus nothing after a flow-limitation step, one after a moderate-snoring step and two
  after a strong event or step (obstructive apnea or hypopnea, six snoring breaths). That is 2 2 1 1 / 3 3 2 2 /
  4 4 3 3. The previous build waited 4 after a strong event and 2 after anything else, whatever the quarter.
* Further steps down: every second quiet epoch when the previous step down started in the lower half of the range,
  every quiet epoch when it started in the upper half (the previous build looked at the quarter the pressure was in).
* Std: the snoring step at the end of an epoch is not added when the epoch already had a strong event.
* Whole-night conformity (model fed with the device's own classification, second by second, within 0.49 hPa):
  dYn 91.2 % -> 94.2 % (21 nights, 90.1 h; the rule was picked among 145 candidates on the other nights and applied
  to the night left out, and all 21 picks were this rule), Std 98.1 % -> 99.6 % (one night, 4.2 h, not used in any
  pick). Seconds reproduced exactly: 62.5 % -> 76.3 % in dYn. **dYn is still below the 95 % criterion.**
* Where the rest is, by experiment: the epoch grid rebuilt from the card costs nothing (0.0 point); with the device's
  steps down given the rises alone reach 97.6 %, with its rises given the steps down alone reach 98.0 %. The open part
  of the rises is the snore step (it comes about 3.5 s after the sixth snoring breath and may land in the next
  epoch); two refinements of it were tried and are not in the code because they did not hold on nights left out.

**2. softPAP: breathing phase.** The prisma records the phase it uses. The detector of the previous build (flow
threshold of 1.3 L/min) agreed with it in 87.8 % of the samples and changed phase about 0.2 s early.

* New detector: inspiration when the flow has stayed above 7.0 L/min for 15 passes (0.15 s); expiration when it falls
  below +2.0 L/min, before it crosses zero; shortest phase 0.30 s; no phase after 2.72 s without flow, and from "no
  phase" expiration only with real expiratory flow. Phase agreement 97.9 %.
* Pressure sample by sample against the recorded pressure (within 0.49 hPa, 10 minutes of each recording): level 3
  71.0 % -> 95.4 % (21 recordings; 95.3 % with the detector chosen on one half and measured on the other; 96.2 % is
  what the same shape reaches with the device's own phase), level 2 81.2 % -> 93.7 % (one recording; 95.4 % with the
  device's phase). Level 1 has no recorded night: its depths come from the P28 firmware and are not measured.

**Code.** The first area would have passed the start of the PCV package, so the three menu routines moved to the
second area, after the card-record routine.

* First area 2528 bytes at 0x0803E000-0x0803E9DF: `lw_flat_step` 0x0803E09E (pressure law), `lw_epr_step` 0x0803E49C
  (softPAP), `lw_level_vtable` 0x0803E8EC.
* Second area 472 bytes at 0x0803BA00-0x0803BBD7: `lw_snore_step` 0x0803BA00, `lw_apnea_step` 0x0803BA64 and
  `lw_epr_record` 0x0803BA80 where they were; new there `add_row` 0x0803BB50, `lw_hook_mask` 0x0803BB84, `lw_hook_epr`
  0x0803BBA0, `lw_hook_eprlevel` 0x0803BBBC. `tools/check_stack.py` accepts hook targets in either area and checks
  that the second area also replaces erased flash only.
* State words: w2 bits 25-27 are the quiet epochs wanted before the first step down and bit 28 says the further
  steps come every epoch (they were two flags about strong events). w1 is repacked: bits 0-1 phase, 2-10 passes in
  the phase, 11-19 predicted expiration time, 20-26 time without flow in units of 4 passes, 27-30 passes in a row
  with inspiratory flow, 31 valid. The card-record routine and the other packages read only bits 0-1 and 31.
* `patch.json`: 24 regions, 3585 bytes in the three variants.

| Variant | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| `.` | `60d7846b...` | `d442be4e0d00c75e5073b0891c1cee51cdf04317` |
| `from_v22h` (-> v24) | `08131c45...` | `993ef32f0420254a47b0facbabd3eb906d589fda` |
| `from_v23h` (-> v25) | `2542f7dc...` | `88d4f6e2aa517a3f02f73fc511d067660baa6361` |

**Tested** on the final image of the chain only (v27, `7515a7dc...`), in Unicorn: `unit_test_apaplow.py` 40 checks, all
ok, the code equal to the reference model on every pass (largest difference 0). Not run: the emulator, any device.

> **State of this document.** This section is the newest; the sections below it were written for earlier builds.
> Where they give the SHA-1 of an output image, its checksums, byte counts, or the address or byte listing of a
> routine named here as changed or moved, the numbers of this section are the ones that hold. `patch.json`,
> `payload/`, `src/` and `tools/` of every variant are those of this revision, and `src/build_payload.py` and
> `tools/check_stack.py` pass on them.


## Revision 2026-11-22: pressure law measured over whole nights, relief on the SD card

**Pressure response.** The law of the previous build matched the step sizes read from the P28 firmware but was never
compared with a device as a trajectory. On the card of a prisma 20A (22 nights, 94 h; std and dYn; the model fed
with the epochs and events the device itself recorded and compared second by second with its target pressure,
tolerance 0.5 cmH2O) it agreed 67 % of the time in dYn and 76 % in std. What the card shows, and the payload now does:

* every obstructive apnea or hypopnea is answered **at once** with the strong step (1.5 / 1.0 / 1.0 / 0.5 hPa by
  quarter of the pressure range), the next one not before about 45 s (the old build waited for three events);
* an epoch with **two to five snoring breaths** ends with the **medium step** 1.0 / 1.0 / 0.5 / 0.5 hPa (the table
  read at 0x081C6E58 of the P28 firmware, whose trigger was unknown; on the device a RERA does the same, but the
  ResMed has no detector for it);
* an epoch is answered once, by the strongest thing it had (strong, medium, mild);
* the first step down comes **four** quiet epochs after a strong event and **two** after a medium or mild step (it
  was three in every case); the rest of the decrease is unchanged.

With these rules the same comparison gives 91.2 % in dYn (21 nights, the waits chosen leaving each night out) and
98.1 % on the std night, which took no part in any choice. softPAP level 2 (drop 2.0 / 2.5 hPa below 8 / below 12 hPa,
no rise in inspiration) and the std tables were measured on that night and equal what the payload already did;
softPAP level 1 has not been measured on a device (its depths are the ones read from the P28 firmware).
Limit: this compares the law given the device's own detectors; in the S10 the events come from the ResMed detectors.

**SD card.** With softPAP the card showed `EprPress.2s` equal to `Press.2s`. New routine `lw_epr_record` on the
pointer at 0x080F886C: it calls `lw_epr_step` (which calls what the pointer held: the factory routine, or `kp_epr_step`
in an image with the KairosPAP package) and, while softPAP follows the breathing, lowers float variable 0x91 to
therapy pressure - depth of the level. Nothing reads that variable to control pressure.

**Layout.** Main area 2508 bytes at 0x0803E000-0x0803E9CB (it may not pass 0x0803EA10, where the PCV package
begins); second area 336 bytes at 0x0803BA00-0x0803BB4F with `lw_snore_step` 0x0803BA00, `lw_apnea_step` 0x0803BA64
and `lw_epr_record` 0x0803BA80. `lw_flat_step` 0x0803E124 (the pressure law, rewritten), `lw_epr_step` 0x0803E4FC,
`lw_level_vtable` 0x0803E8D8; the menu routines are where they were. State: word w0 bits 16-20 are now the wait after
a strong step; word w2 has two new bits (25, 26).

**Numbers.** 24 regions, 3429 bytes. Output images: base + APAP `210ebf98db04779c82b9084228f8467b9cb43729`
(checksums 2821 / edc0); v24 `6a02cbb2f52c70e26eb7b927c82c1d244d0a0e28` (b16f / 4ee7); v25
`50a7c4219bf4be7b84ecd1f232c94bf1c97328b2` (871b / 4c78).

**Proven.** `tools/unit_test_apaplow.py` (reference model rewritten for the new law) on the image that carries every
package (v27 of this revision): 39 checks, all ok, payload equal to the model on every pass. The card record: 153
behaviour checks on the same image (see the KairosPAP package). Not run in the emulator in this revision.

> **State of this document.** The sections below this one were written for the previous build. Where they give the
> SHA-1 of an output image, its checksums, the region count, or byte listings of a routine named here as changed or
> moved, the numbers of this revision are the ones that hold; `patch.json`, `payload/`, `src/` and `tools/` of every
> variant are those of this revision, and `src/build_payload.py` and `tools/check_stack.py` pass on them.


In the images built with airbreak-plus, **Mode APAP** is a copy of Mode AutoSet: same menu, same
therapy. This patch gives that one mode the behaviour of a Löwenstein APAP. The mode keeps its
name: the Mode row still reads "APAP".

- In that mode the automatic pressure no longer follows the ResMed AutoSet response. It follows the
  step rules read from the firmware of a Löwenstein prisma SMART / SOFT (the "P28" platform), with
  the two variants **std** and **dyn**, chosen with a new row **APAP**.
- In that mode EPR is replaced by **softPAP**: a new row **softPAP** (On / Off) and a new row
  **softPAP Level** (1, 2, 3), which is shown only while softPAP is On. The three factory EPR rows
  (EPR, EPR Type, EPR Level) are hidden. softPAP works during the whole therapy, not only during
  the ramp.
- The three new rows are edited like the factory EPR Level row: pressing the dial on the row starts
  the edit, turning the dial walks through the values, pressing again stores the choice.
- Every other mode, Mode AutoSet included, is unchanged in menu and in therapy: each injected
  routine first checks the Mode setting and, when it is not APAP, only calls the routine it replaced.

The Settings list in Mode APAP, from the top: Mode (APAP), Max Pressure, Min Pressure,
**APAP** (std / dyn), Mask, Comfort (section header), Ramp Time, Start Pressure (shown by the
firmware only while Ramp Time is not Off, as in every mode), **softPAP** (On / Off),
**softPAP Level** (1 to 3, only while softPAP is On), then the rest of the list as before.

**Where the numbers come from.** Read this before relying on the therapy:

| Part | Source |
|---|---|
| Step sizes, pressure quarters, event counts, epoch length, size of the decrease, std / dyn difference, the apnea ceiling of 13.0 hPa | Read from the P28 firmware (`Update35298.bin`) and run in an emulator; summary in `ref/lowenstein_p28_findings.md`. The step sizes of the dyn variant were afterwards found again, quarter by quarter, in recordings of a prisma 20A (`ref/prisma20a_measurements.md`) |
| Pace of the decrease (how many quiet epochs before each step down) | **Measured** on those recordings |
| softPAP levels 1 and 2: depth, drop rate, hold time, timed return | Read from the same firmware |
| **softPAP level 3** | **Measured**, not taken from code: 97.9 hours of recordings of a prisma 20A running APAP with softPAP 3 (`ref/prisma20a_measurements.md`). The inspiratory increase, the fact that it is not limited by the maximum pressure, and the shape of the pressure inside the inspiration come from there; the expiratory part is the level 2 relief of the P28 firmware, which the recordings confirm (same depths, same pressure limits). In the relief block of the P28 firmware that was read, only the branches for level 1 and level 2 were found |
| Which ResMed detector stands for which Löwenstein event, and several rules of use (section 5.4) | This patch's own choice |
| Breath-phase detection used by softPAP | The one of the *KairosPAP* package of this folder (flow threshold and timing), not Löwenstein's |

The event detectors are still ResMed's: the patch changes how the pressure answers to events, not
how events are recognised. This is therefore not a Löwenstein machine; it is the Löwenstein
response rules driven by the ResMed detectors. Nothing here was validated on a device or on a
person.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are three variants of the same patch, for three input images (ASV line only):

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | base → base + this patch (`…-0401-APAPLowenstein.bin`) | `60d7846b…` → `95c541c3878758ba780ab56b28bbcd3fce2b6b65` |
| `from_v22h/` | v22h → **v24** (`…_v24_…_RampAuto_AutoLight.bin`) | `08131c45…` → `c9ddbb875fc771a1e1e3ed5e576630ca320ae30c` |
| `from_v23h/` | v23h → **v25** (`…_v25_…_AutoLight_KPAP.bin`) | `facbc48f…` → `a1e56dd43f89b3ab873e5b18b42599934f555502` |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. The v22h and v23h images are
the outputs of the *Res Hour Counter* package (`from_v22/`, `from_v23/`), in its build with the
"Complete" window (`08131c45…`, `facbc48f…`). This file describes the
base variant; section 12 lists what differs in the others.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 23 regions (3157 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/apaplow_code.bin` | 2572 bytes of code and tables injected at `0x0803E000` |
| `payload/apaplow.lst`, `payload/apaplow.sym` | Disassembly and symbol map of the payload |
| `src/apaplow.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_apaplow.py` | Runs the injected therapy routines of an image in Unicorn against a reference model (section 9.1) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 9.3) |
| `ref/lowenstein_p28_findings.md` | What was read from the P28 firmware, with the address of every constant |
| `ref/prisma20a_measurements.md` | What was measured on the recordings of a prisma 20A (softPAP level 3, steps and pace of the APAP) |
| `screens/` | Emulator screenshots referred to in section 9.2 |
| `from_v22h/`, `from_v23h/` | The other variants: `patch.json`, `apply_patch.py`, `payload/` (section 12) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1, checks that every patched site holds the expected
bytes, writes the new bytes, recomputes the block checksums and checks the SHA-1 of the result. If
anything does not match, nothing is written. For the v22h image use the `apply_patch.py` inside
`from_v22h/`, for the v23h image the one inside `from_v23h/`.

## 3. Background

### 3.1 Mode APAP in these images

The Mode setting is the option variable `0x020D`. Its twelve values are 0 CPAP, 1 AutoSet,
2 APAP, 3 S, 4 ST, 5 T, 6 VAuto, 7 ASV, 8 ASVAuto, 9 iVAPS, 10 PAC, 11 AutoSet for Her. The therapy
code does not look at this variable but at an internal running mode (therapy integer variable
`0x6F`), and the values 1, 2 and 11 of Mode all select the same running mode, the AutoSet one. So
Mode APAP runs exactly the AutoSet code. The injected routines therefore read the Mode setting
itself (`variable_get_by_id(0x020D) == 2`) to tell APAP from AutoSet.

The therapy keeps its working values in two arrays: integer variables at `0x2000E750 + 4 × n` and
float variables `0x7E` words above, at `0x2000E948 + 4 × n`. The factory code reaches them through
two small getters, `0x080A0840` (integer) and `0x080A082A` (float). Pressures are in cmH₂O.

### 3.2 The factory AutoSet response: three modules and a sum

The automatic pressure is made of three components above the minimum pressure, each kept by its
own module. A module is an object with a method table; the seventh entry of the table (offset
`0x18`) is its **step** routine. Measured in the emulator during therapy: the EPR step is called on
every pass of the therapy loop (10 ms; 578 calls in about 5.8 s) and the three AutoSet steps on
every tenth pass (100 ms; 58 calls each in the same time).

| Module | Method table | Step entry | Factory step | Component it keeps |
|---|---|---|---|---|
| Flow limitation (flattening) | `0x080F8B00` | `0x080F8B18` | `0x080B7230` | float variable `0xA2` |
| Snore | `0x080F9298` | `0x080F92B0` | `0x080B2F88` | float variable `0xD5` |
| Apnea | `0x080F8D40` | `0x080F8D58` | `0x080B96F4` | float variable `0x2B` |
| Sum of the three | `0x080F889C` | `0x080F88B4` | `0x080B9C54` | float variable `0x28` (automatic pressure) |
| EPR | `0x080F8854` | `0x080F886C` | `0x080BC080` | float variable `0x29` (relief term) |

The four tables before the patch (the last word of each line is the step entry):

```
080F8B00  c1 71 0b 08 00 00 00 00 00 00 00 00 cd 71 0b 08 d3 71 0b 08 17 72 0b 08 31 72 0b 08
080F9298  23 2f 0b 08 00 00 00 00 00 00 00 00 2f 2f 0b 08 35 2f 0b 08 81 2f 0b 08 89 2f 0b 08
080F8D40  5d 96 0b 08 00 00 00 00 00 00 00 00 69 96 0b 08 71 96 0b 08 d9 96 0b 08 f5 96 0b 08
080F8854  75 c0 0b 08 00 00 00 00 00 00 00 00 61 c3 0b 08 71 c3 0b 08 53 c4 0b 08 81 c0 0b 08
```

The sum module reads the three components and writes the automatic pressure. Its beginning:

```
080B9C54  10 b5        push    {r4, lr}
080B9C56  8e b0        sub     sp, #0x38
080B9C58  04 46        mov     r4, r0
080B9C5A  c9 21        movs    r1, #0xc9
080B9C5C  0d a8        add     r0, sp, #0x34
080B9C5E  e6 f7 e4 fd  bl      #0x80a082a          float 0xC9: the floor of the automatic pressure
080B9C62  76 21        movs    r1, #0x76
080B9C64  0c a8        add     r0, sp, #0x30
080B9C66  e6 f7 eb fd  bl      #0x80a0840          integer 0x76: not 0 while the pressure is held at the minimum
080B9C6A  a2 21        movs    r1, #0xa2
080B9C6C  04 a8        add     r0, sp, #0x10
080B9C6E  e6 f7 dc fd  bl      #0x80a082a          flattening component
080B9C72  d5 21        movs    r1, #0xd5
080B9C74  03 a8        add     r0, sp, #0xc
080B9C76  e6 f7 d8 fd  bl      #0x80a082a          snore component
080B9C7A  2b 21        movs    r1, #0x2b
080B9C7C  02 a8        add     r0, sp, #8
080B9C7E  e6 f7 d4 fd  bl      #0x80a082a          apnea component
080B9C82  28 21        movs    r1, #0x28
080B9C84  08 a8        add     r0, sp, #0x20
080B9C86  e6 f7 d0 fd  bl      #0x80a082a          automatic pressure
080B9C8A  0c 98        ldr     r0, [sp, #0x30]
080B9C8C  00 68        ldr     r0, [r0]
080B9C8E  00 28        cmp     r0, #0
080B9C90  40 f0 a5 80  bne.w   #0x80b9dde
```

When integer `0x76` is 0 the result is `float 0x28 = float 0xC9 + float 0xA2 + float 0xD5 +
float 0x2B`, limited by `0x080BA092` to the range from float `0xC9` to float `0x09` (the Max
Pressure setting). **This module is not changed by the patch.** The patch makes the snore and apnea
components 0 in Mode APAP and lets the flattening component carry the whole pressure above the
minimum, so the factory sum and its limits keep working as they are.

### 3.3 The factory EPR module and the final pressure command

The EPR module keeps a state byte at offset `0x15` of its object (0 off, 1 active, 2 fading out)
and writes the relief term, float variable `0x29` (zero or negative). Its step routine begins:

```
080BC080  10 b5        push    {r4, lr}
080BC082  86 b0        sub     sp, #0x18
080BC084  04 46        mov     r4, r0
080BC086  2d 21        movs    r1, #0x2d
080BC088  04 a8        add     r0, sp, #0x10
080BC08A  e4 f7 ce fb  bl      #0x80a082a          float 0x2D: therapy pressure after the ramp
080BC08E  90 21        movs    r1, #0x90
080BC090  03 a8        add     r0, sp, #0xc
080BC092  e4 f7 ca fb  bl      #0x80a082a
080BC096  29 21        movs    r1, #0x29
080BC098  05 a8        add     r0, sp, #0x14
080BC09A  e4 f7 c6 fb  bl      #0x80a082a          float 0x29: the relief term
080BC09E  20 46        mov     r0, r4
080BC0A0  00 f0 2a f9  bl      #0x80bc2f8
080BC0A4  91 21        movs    r1, #0x91
080BC0A6  02 a8        add     r0, sp, #8
080BC0A8  e4 f7 bf fb  bl      #0x80a082a
080BC0AC  60 7d        ldrb    r0, [r4, #0x15]
080BC0AE  01 28        cmp     r0, #1
080BC0B0  02 d0        beq     #0x80bc0b8          active
080BC0B2  02 28        cmp     r0, #2
080BC0B4  18 d0        beq     #0x80bc0e8          fading out
080BC0B6  62 e0        b       #0x80bc17e          off: the relief term is written as 0
```

The final pressure command is computed afterwards by `0x080BC992`:

```
080BC992  00 b5        push    {lr}
080BC994  2d ed 02 8b  vpush   {d8}
080BC998  85 b0        sub     sp, #0x14
080BC99A  29 21        movs    r1, #0x29
080BC99C  04 a8        add     r0, sp, #0x10
080BC99E  e3 f7 44 ff  bl      #0x80a082a          relief term
080BC9A2  2d 21        movs    r1, #0x2d
080BC9A4  03 a8        add     r0, sp, #0xc
080BC9A6  e3 f7 40 ff  bl      #0x80a082a          therapy pressure
080BC9AA  0d 21        movs    r1, #0xd
080BC9AC  02 a8        add     r0, sp, #8
080BC9AE  e3 f7 3c ff  bl      #0x80a082a          upper limit
080BC9B2  03 98        ldr     r0, [sp, #0xc]
080BC9B4  90 ed 00 0a  vldr    s0, [r0]
080BC9B8  04 98        ldr     r0, [sp, #0x10]
080BC9BA  d0 ed 00 0a  vldr    s1, [r0]
080BC9BE  02 98        ldr     r0, [sp, #8]
080BC9C0  30 ee 20 8a  vadd.f32 s16, s0, s1
080BC9C4  90 ed 00 0a  vldr    s0, [r0]
080BC9C8  b4 ee 48 0a  vcmp.f32 s0, s16
080BC9CC  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080BC9D0  48 bf        it      mi
080BC9D2  b0 ee 40 8a  vmov.f32 s16, s0
```

That is `command = min(float 0x2D + float 0x29, float 0x0D) + float 0x34`. **This routine is not
changed either** (in v23h / v25 its caller slot is the hook of the *KairosPAP* package, which acts
only in Mode CPAP and Mode AutoSet). softPAP is delivered by writing float `0x29`, the same term
EPR writes, so everything downstream of it is the factory path. A positive term (level 3 during
inspiration) is accepted by that formula and is limited by float `0x0D`.

### 3.4 The clinical Settings list: three call sites

The clinical Settings list is built once, with all its rows; which rows are shown is decided
afterwards by the visibility of the variable each row is bound to. The rows of interest are
appended here (r4 is the list; `0x08065D54` creates an option item for a variable id,
`0x0806645C` an option item that is edited in place, `0x08064E8C` is `scrollbar_add_item`):

```
08062406  00 21        movs    r1, #0
08062408  40 f2 13 20  movw    r0, #0x213
0806240C  03 f0 a2 fc  bl      #0x8065d54          option item of variable 0x213: Mask
08062410  01 00        movs    r1, r0
08062412  20 00        movs    r0, r4
08062414  9c f0 08 ff  bl      #0x80ff228          airbreak-plus hook that appends it
```

```
08062568  00 21        movs    r1, #0
0806256A  40 f2 32 20  movw    r0, #0x232
0806256E  03 f0 f1 fb  bl      #0x8065d54          option item of variable 0x232: EPR (On / Off)
08062572  01 00        movs    r1, r0
08062574  20 00        movs    r0, r4
08062576  02 f0 89 fc  bl      #0x8064e8c          append
0806257A  00 21        movs    r1, #0
0806257C  4f f4 0d 70  mov.w   r0, #0x234
08062580  03 f0 e8 fb  bl      #0x8065d54          option item of variable 0x234: EPR Type
08062584  01 00        movs    r1, r0
08062586  20 00        movs    r0, r4
08062588  02 f0 80 fc  bl      #0x8064e8c          append
0806258C  1c 20        movs    r0, #0x1c
0806258E  01 f0 e5 fb  bl      #0x8063d5c          allocate
08062592  00 28        cmp     r0, #0
08062594  04 d0        beq     #0x80625a0
08062596  00 22        movs    r2, #0
08062598  70 21        movs    r1, #0x70
0806259A  03 f0 5f ff  bl      #0x806645c          in-place item of variable 0x70: EPR Level
0806259E  00 e0        b       #0x80625a2
080625A0  00 20        movs    r0, #0
080625A2  01 00        movs    r1, r0
080625A4  20 00        movs    r0, r4
080625A6  02 f0 71 fc  bl      #0x8064e8c          append
```

The three calls at `0x08062414`, `0x08062576` and `0x080625A6` are the ones the patch redirects, to
put a new row in front of Mask, of EPR and of EPR Level. The call at `0x08062414` already goes to
a hook of the base image (in v22h and v23h to a hook of a later package); the patch keeps that
target and calls it after adding its own row (section 12).

### 3.5 Which rows are shown in which mode

Two tables decide the visibility of a row by mode.

**The factory table** (configuration table 24, at `0x0800AC44`): 49 records of 14 bytes, a 16-bit
variable id followed by one byte per Mode value 0 to 11 (1 = shown). Its only reader is
`0x08076858`, which calls `variable_set_visible` (`0x08066D72`) for every record when the mode
changes. The four EPR records before the patch:

```
0800AC8A  32 02 01 01 01 00 00 00 00 00 00 00 00 01
0800AC98  33 02 01 01 01 00 00 00 00 00 00 00 00 01
0800ACA6  70 00 01 01 01 00 00 00 00 00 00 00 00 01
0800ACB4  34 02 01 01 01 00 00 00 00 00 00 00 00 01
```

They are EPA `0x0232` (the EPR On / Off row), EPX `0x0233` (the Pressure Relief row of the
patient's My Options), EPR `0x0070` (EPR Level) and EPT `0x0234` (EPR Type): shown in CPAP,
AutoSet, APAP and AutoSet for Her.

**The airbreak-plus registry** (in the code block, records of 8 bytes: container, kind, variable
id, 32-bit mask of the Mode values in which the variable is visible), which the base image uses
for the rows it adds. It ends at the first erased record:

```
080637BE  02 01 9a 00 ff 0f 00 00
```

is its last record in the base image, and `0x080637C6` the terminator.

### 3.6 Strings

Each string id has an 8-byte record in the string directory at `0x08004260` (maximum length, then
a pointer to an array with one 16-bit index per language); the index selects an entry of the raw
table of text pointers, whose base is `0x0801FAD0`. The routine that returns the text of an id:

```
0806D0CA  38 b5        push    {r3, r4, r5, lr}
0806D0CC  04 46        mov     r4, r0
0806D0CE  a7 f7 17 fa  bl      #0x8014500          language tables
0806D0D2  b4 f9 00 40  ldrsh.w r4, [r4]            string id
0806D0D6  05 46        mov     r5, r0
0806D0D8  97 f7 12 f8  bl      #0x8004100
0806D0DC  80 68        ldr     r0, [r0, #8]        directory
0806D0DE  29 68        ldr     r1, [r5]            raw table of the language
0806D0E0  00 eb c4 00  add.w   r0, r0, r4, lsl #3  record = directory + 8 × id
0806D0E4  40 68        ldr     r0, [r0, #4]        index array
0806D0E6  00 88        ldrh    r0, [r0]
0806D0E8  51 f8 20 00  ldr.w   r0, [r1, r0, lsl #2]
0806D0EC  32 bd        pop     {r1, r4, r5, pc}
```

Neither the id nor the index is checked against the size of a table. A record placed anywhere
above the directory therefore has a valid id, `(address − 0x08004260) / 8`, and a pointer slot
placed anywhere above the raw table has a valid index, `(address − 0x0801FAD0) / 4`, as long as
both numbers stay positive 16-bit values. The patch uses this to add strings in erased flash
without moving the directory or the raw table: records at `0x0803D800` have the ids 29364 and up,
pointer slots at `0x0803D920` the indices 30612 and up.

### 3.7 Window memory, and the two kinds of option row

The display library gets a fixed block of memory for its windows:

```
0807BD02  80 b5        push    {r7, lr}
0807BD04  48 f6 94 61  movw    r1, #0x8e94         36500 bytes
0807BD08  05 48        ldr     r0, [pc, #0x14]     at 0x680000C0 (external RAM)
0807BD0A  ff f7 c9 fa  bl      #0x807b2a0
0807BD0E  38 20        movs    r0, #0x38
0807BD10  ff f7 cd fa  bl      #0x807b2ae
```

Every row of every list takes part of it for as long as the firmware runs. Measured free bytes
after start-up (allocator context at `0x6800B0C8`): 5696 in the base image, 808 in v22h, 496 in
v23h. The block cannot be enlarged without moving other static data behind it.

The firmware has two classes for a row bound to an option variable:

| Class | Method table | Created by | How it is edited | Window memory per row |
|---|---|---|---|---|
| Option item with a page | `0x080F3714` | `0x08065D54` in these images (Mask, EPR, EPR Type, …) | pressing the dial opens a page with Cancel and one row per option | about 312 to 347 bytes (the page and its rows are created together with the item) |
| Option item edited in place | `0x080F2BB8` | `0x0806645C` (the factory **EPR Level** row) | pressing the dial starts the edit on the row itself, turning it changes the value, pressing again stores it | 52 bytes |

(`0x08065D54` creates the second kind only when `0x08066F76(0x4D)` returns 1, a firmware setting
that was not decoded further; in these images the rows it creates open a page.)

Three rows of the first kind do not fit in v23h: a first build of this patch that used
`0x08065D54` stopped on the start-up logo, in the firmware's fatal-error loop at `0x080750D6`
(window creation failed). The three new rows are therefore of the second kind, created with the
factory constructor `0x0806645C`. Measured free bytes after start-up with the patch: 5540 (base),
652 (v24), 340 (v25).

The methods of that class that matter here (the object is 0x1C bytes; offset `0x0A` holds the id
of the variable, offset `0x10` the flag byte, offset `0x18` the value being edited):

| Entry | Factory routine | What it does |
|---|---|---|
| 12 | `0x0806E4C8` | copies the visibility of the variable into bit 4 of the flag byte; returns 1 if the bit changed |
| 18 | `0x080662BA` | the dial was pressed on the row: enters the edit state and loads the value (entry 28) |
| 9 | `0x08066300` | a turn of the dial while editing: passed on to the step routine |
| 30 | `0x080664B6` | step: next (`0x08066D30`) or previous (`0x08066D20`) option; redraws if the value changed |
| 25 | `0x08066500` | text of the option being edited |
| 27 | `0x0806632C` | the dial was pressed again: stores the value (entry 29, `variable_set_by_id`) and leaves the edit |

A list is refreshed by `0x0806510C`, which calls entry 12 of **every** item and rearranges the list
when any of them reports a change. A row therefore appears or disappears by itself when entry 12
answers differently. The patch uses this for softPAP Level (section 4).

### 3.8 The three variables

RPO (`0x0239`), RPH (`0x023A`) and RPW (`0x023B`) are option variables of the factory Reminders
feature, which airbreak-plus removes; the base image leaves them unused, with an empty name. They
are stored settings (they keep their value with the power off). Their 20-byte descriptors before
the patch:

```
080088F4  07 00 00 00 08 01 de 00 01 02 00 00 03 00 00 00 de 00 00 00
08008908  07 00 00 00 08 01 de 00 01 02 00 00 03 00 00 00 de 00 00 00
0800891C  07 00 00 00 08 01 de 00 01 02 00 00 03 00 00 00 de 00 00 00
```

Offset 6 is the name string (222, an empty string), offset 8 the default value (1), offset 9 the
number of options (2), offset `0x0C` the mask of allowed options, offset `0x10` the string of the
first option. The default is not changed, because a machine that already ran one of these images
has the value 1 stored in all three. For APAP and softPAP the meaning of the values was chosen so
that 1 is the quiet choice (APAP = std, softPAP = Off). For softPAP Level the three options are
"1", "2", "3" with the values 0, 1, 2, so a stored 1 is level 2.

## 4. What the patched firmware does

**Menu.**

- Option 2 of Mode keeps the factory text, "APAP".
- The list builder creates three more rows, bound to RPO, RPH and RPW, with the factory class of
  an option item edited in place: "APAP" in front of Mask, "softPAP" in front of the EPR row,
  "softPAP Level" in front of the EPR Level row. Three registry records make the three variables
  visible in Mode APAP only, so the rows exist in the list in every mode but are shown only in
  APAP.
- The softPAP Level row gets a method table of its own: a copy of the factory table with entry 12
  replaced. The replacement runs the factory routine and then clears the visibility bit while
  softPAP is Off. The row is therefore shown only in Mode APAP with softPAP On, and it appears or
  disappears as soon as softPAP is changed.
- The four EPR variables (EPR, Pressure Relief of My Options, EPR Type, EPR Level) are no longer
  visible in Mode APAP. In every other mode their records are untouched.
- Editing is the factory behaviour of the class: press, turn, press (section 3.7). softPAP Level
  offers 1, 2 and 3; switching softPAP Off is what turns the relief off.

**Pressure response** (Mode APAP only; details in section 5).

- The three factory steps still run every pass, so their detectors and the firmware's event
  counters stay current, but what they add to their components is discarded: the snore and apnea
  components are held at 0 and the flattening component is replaced by the pressure above the
  minimum computed by `lw_titrate`.
- While the factory code holds the automatic pressure at the minimum (integer `0x76` not 0), the
  state of the new response is cleared and nothing is added.

**softPAP** (Mode APAP only).

- The factory EPR module is kept in its "off" state every pass, whatever the stored EPR settings
  are; then, if softPAP is On, the relief term is written by `lw_softpap` for the chosen level
  (stored option 0, 1, 2 = level 1, 2, 3). With softPAP Off the term is 0.
- softPAP acts whenever therapy runs in Mode APAP; there is no "ramp only" choice.

## 5. The rules, and the origin of each number

Löwenstein pressures are in hPa; the code multiplies every one by 1.0197 to get cmH₂O.

### 5.1 Pressure response (`lw_titrate`)

Time is divided into **epochs** of 124 s (12400 passes), counted from the pass counter of the
therapy loop (integer variable 0). Nothing is added before the first epoch boundary.

The pressure range between the Min Pressure and Max Pressure settings is divided into four
**quarters** (a range below 0.5 hPa counts as 0.5 hPa); a pressure exactly on a boundary belongs
to the upper quarter. Every table below is indexed by the quarter the pressure is in.

| | below 25 % | 25 to 50 % | 50 to 75 % | above 75 % | Used for |
|---|---|---|---|---|---|
| Strong step, hPa | +1.5 | +1.0 | +1.0 | +0.5 | obstructive apnea, hypopnea, snoring |
| Mild step, dyn, hPa | +0.5 | +0.5 | +0.2 | 0 | flow limitation |
| Mild step, std, hPa | +0.5 | 0 | 0 | 0 | flow limitation |
| Decrease, hPa | −0.25 | −0.25 | −0.5 | −1.0 | one step down |
| Quiet epochs between two steps down | 2 | 2 | 1 | 1 | once the decrease has begun |
| Strong events before a step | 3 | 3 | 2 | 1 | |
| Flow-limited breaths in one epoch before a step | 5 | 4 | 4 | 3 | |

- **Apneas and hypopneas.** Each one counts. When the count reaches the number for the quarter, a
  strong step is made, and so is the next event; the event after two steps in a row is passed over,
  then two more step, and so on. Starting at the minimum pressure this gives: nothing on the first
  and second event, a step on the third and fourth, none on the fifth, a step on the sixth and
  seventh. These steps stop at 13.0 hPa (or at Max Pressure if that is lower).
- **Snoring, dyn.** Six snoring breaths since the epoch began, or since the last snore step, give
  one strong step at once; at most two per epoch.
- **Snoring, std.** Six or more snoring breaths in the epoch give one strong step at the end of
  the epoch.
- **Flow limitation.** At the end of an epoch, if the number of flow-limited breaths reached the
  number for the quarter, one mild step. This is the only place where std and dyn use different
  tables: std answers flow limitation only in the lowest quarter of the range.
- **Decrease.** An epoch is **quiet** when it had no apnea and no hypopnea, no snore step, fewer
  than six snoring breaths left over and fewer flow-limited breaths than a step needs. Single
  snoring or flow-limited breaths do not make an epoch busy. After three quiet epochs in a row the
  pressure goes one step down and the event count starts again; from then on it goes one step down
  every second quiet epoch in the lower half of the range and every quiet epoch in the upper half,
  until an epoch is not quiet. Then the wait of three quiet epochs starts again.
- The pressure never passes Max Pressure and never goes below Min Pressure.

### 5.2 softPAP levels 1 and 2 (`lw_softpap`)

| Therapy pressure | below 8 hPa | 8 to 12 hPa | 12 hPa and above |
|---|---|---|---|
| Level 1, drop in hPa | 1.0 | 1.3 | 1.6 |
| Level 2, drop in hPa | 2.0 | 2.5 | 3.0 |

- At the start of expiration the pressure drops by 0.35 hPa per pass until the depth is reached
  (30 to 90 ms), stays there for 0.5 s, then returns in a straight line timed to end at 95 % of the
  expected length of the expiration.
- The expected length starts at 2.5 s and moves 30 % of the way towards each measured expiration,
  within 0.35 to 4 s.
- The relief term never changes by more than 0.66 hPa in one pass, and the drop never takes the
  pressure below 4.0 cmH₂O.
- During inspiration the term is 0.

### 5.3 softPAP level 3

Three pressure levels in each breath: during inspiration the pressure is **raised** above the
therapy pressure; at the start of expiration it drops to the level 2 depth below the therapy
pressure; by the end of expiration it is back at the therapy pressure.

| Therapy pressure | below 8 hPa | 8 to 12 hPa | 12 hPa and above |
|---|---|---|---|
| Inspiratory increase, hPa | 1.0 | 1.0 | 1.0 |
| Drop at the start of expiration, hPa (level 2) | 2.0 | 2.5 | 3.0 |

- **Inspiration.** The increase rises by 0.05 hPa per pass from the start of inspiration (full size
  after 0.2 s) and is held until 0.8 s after the start of inspiration. From then on the pressure
  falls in a straight line, at the rate that would take it from the raised pressure to the
  expiratory low in 2.69 s (1.11, 1.30 and 1.48 hPa per second in the three bands), until the
  expiration begins. In a long inspiration it therefore passes below the therapy pressure; it stops
  at the expiratory low.
- **Expiration.** As level 2 (section 5.2). When the pressure is already below the therapy pressure
  at the start of expiration, the drop continues from there.
- **The increase is not limited by the Max Pressure setting.** With the therapy pressure at Max
  Pressure the inspiratory pressure is 1.0 hPa above it. Only a fixed limit of 21.0 cmH₂O, which is
  1.0 cmH₂O above the highest pressure of the mode (20.0), limits it: with the therapy pressure at
  20.0 cmH₂O the inspiratory pressure is 21.0. This is how the measured machine behaves (next
  paragraph). The final pressure command of the firmware (section 3.3) accepts a positive relief
  term; its own limit is float `0x0D`, which holds 30.0 cmH₂O in these images, above the 21.0 used
  here.

**Origin.** These values were measured on the recordings of a prisma 20A (firmware 5.07) set to
APAP 7 to 13 hPa, dYn, softPAP 3: 31 recordings, 97.9 hours. The machine records, once a second,
its three pressure targets (inspiration, start of expiration, end of expiration) and, five times a
second, the pressure and the breath phase.

| Measured | Value |
|---|---|
| Inspiratory target minus therapy pressure | +1.0 hPa at every therapy pressure from 6.0 to 13.0 hPa |
| Highest inspiratory target | 14.0 hPa with the maximum set to 13.0 |
| Therapy pressure minus target at the start of expiration | 2.0 below 8.0 hPa, 2.5 from 8.0, 3.0 from 12.0; never below 4.0 hPa |
| Inspiration (39 000 breaths) | at the target after 0.2 to 0.4 s; held until 0.72 to 0.85 s after the start; then falling at (increase + drop) / 2.69 s, whatever the length of the breath |
| Expiration (11 500 breaths) | at the low within 0.2 s; held 0.4 to 0.6 s; straight return ending about 0.2 s before the next inspiration |

The expiratory rows agree with the level 2 values read from the P28 firmware. The pressure is
sampled every 0.2 s, so the times above are known to that precision; the rise rate of 0.05 hPa per
pass is the earlier choice of this patch and is compatible with the measurement.

An earlier build of this patch used an increase of 1.0 / 0.7 / 0.5 hPa limited by Max Pressure and
held during the whole inspiration; those were this patch's own choice, made before the recordings
were available.

### 5.4 Origin of each number and rule

| Item | Origin |
|---|---|
| Pass of 10 ms; quarters of the range and the 0.5 hPa minimum range; the four step tables; the std / dyn difference; the 124 s epoch; steps of 6 → 7.5 → 9 → 10 → 11 hPa on the third, fourth, sixth and seventh of a series of apneas or hypopneas; the 13.0 hPa ceiling (default of the P28 parameter "P oA"); dyn snore steps after six breaths, twice per epoch; std snore step at the end of the epoch; flow-limitation step at the end of the epoch; the size of the decrease step | P28 firmware, read and run (`ref/lowenstein_p28_findings.md`). On the prisma 20A recordings (dyn) the same sizes were measured in each quarter: snore steps 1.5 / 1.0 / 1.0 / 0.5 after a median of six snoring events, flow-limitation steps 0.5 / 0.5 / 0.2 / none, decreases 0.25 / 0.25 / 0.5 / 1.0; the epochs last 120 to 125 s |
| Pace of the decrease: the first step three quiet epochs after the last epoch that was not quiet, then every second quiet epoch (lower half of the range) or every quiet epoch (upper half); single events do not hold it | **Measured** on the prisma 20A recordings (788 decreases): 244 s between steps in the two lower quarters, 122 s in the two upper ones; the first step 240 to 580 s after the last increase, most often 360 s; no decrease series ever spans an epoch that the machine classified. An earlier build waited four epochs without any event before every step |
| What makes an epoch not quiet (an apnea or hypopnea, a snore step, six snoring breaths, enough flow-limited breaths for a step) | **Choice of this patch**: the nearest equivalent, with the ResMed detectors, of "an epoch the machine classified" |
| softPAP depths, the 8 and 12 hPa limits, 0.35 hPa per step, 0.5 s hold, return timed to 0.95 × the expected expiration with a cap of 400 steps, 0.66 hPa per step | P28 firmware, read and run |
| Counts {3, 3, 2, 1} for strong events with the "step, step, pass over" cycle | The firmware has four count tables ({2,2,1,1}, {2,2,1,0}, {3,3,2,1}, {5,4,4,3}); which table belongs to which event was not isolated in the code. This choice reproduces the series measured when the firmware was run (lowest quarters). **Choice of this patch** |
| Counts {5, 4, 4, 3} for flow-limited breaths | **Choice of this patch** (assignment of the fourth table) |
| Obstructive apnea = the firmware's own counter CAC (`0x0121`); hypopnea = its counter HYC (`0x0117`); snoring breath = a pass in which the factory snore step raised its component; flow-limited breath = a pass in which the factory flattening step raised its component | **Choice of this patch.** The P28 has its own detectors, which are not ported |
| Central apneas give no step | Follows from using the counter of obstructive apneas only |
| The middle step table of the P28 (+1.0 / +1.0 / +0.5 / +0.5) is not used | On the recordings it is the step made at the end of an epoch of a second obstruction class (event type 2 of the machine's files). What defines that class is not known, and no ResMed detector stands for it here |
| The 13.0 hPa ceiling is fixed | The P28 has a setting for it; no menu row was asked for |
| The epoch grid follows the therapy pass counter; no step before the first boundary | **Choice of this patch**, from the measured P28 behaviour (nothing in the first epoch) |
| Floor of 4.0 cmH₂O for the relief | The P28 uses 4.0 hPa; 4.0 cmH₂O is the lowest pressure of this machine |
| Breath phase from the patient flow (float `0x25`) with a threshold of 1.3 L/min, a minimum phase of 0.28 s and "no phase" after 2.7 s without flow; expiration estimate learned at 30 % per breath | The detector of the *KairosPAP* package of this folder, not Löwenstein's |
| **Level 3** (increase of 1.0 hPa at every pressure, not limited by Max Pressure, held until 0.8 s and then falling at (increase + drop) / 2.69 s; level 2 in expiration) | **Measured** on the prisma 20A recordings (section 5.3). The rise of 0.05 hPa per pass is a choice of this patch. The ceiling of 21.0 cmH₂O was set by the owner of this project (a first build used 20.0) |

## 6. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x080088FA` | 2 | `var_rpo_name` | `de00` | `b472` |
| `0x08008904` | 2 | `var_rpo_options` | `de00` | `b572` |
| `0x0800890E` | 2 | `var_rph_name` | `de00` | `b772` |
| `0x08008918` | 2 | `var_rph_options` | `de00` | `b872` |
| `0x08008922` | 2 | `var_rpw_name` | `de00` | `ba72` |
| `0x08008925` | 1 | `var_rpw_count` | `02` | `03` |
| `0x08008928` | 1 | `var_rpw_mask` | `03` | `07` |
| `0x0800892C` | 2 | `var_rpw_options` | `de00` | `bb72` |
| `0x0800AC8E` | 1 | `mode_table_epa` | `01` | `00` |
| `0x0800AC9C` | 1 | `mode_table_epx` | `01` | `00` |
| `0x0800ACAA` | 1 | `mode_table_epr` | `01` | `00` |
| `0x0800ACB8` | 1 | `mode_table_ept` | `01` | `00` |
| `0x0803D800` | 514 | `new_strings` | `ff` × 514 | `records, index arrays, pointers, texts / section 6.2` |
| `0x0803E000` | 2572 | `payload_code` | `ff` × 2572 | `payload/apaplow_code.bin` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `52` |
| `0x08062414` | 4 | `hook_mask` | `9cf008ff` | `dbf75cfe` |
| `0x08062576` | 4 | `hook_epr` | `02f089fc` | `dbf7b9fd` |
| `0x080625A6` | 4 | `hook_eprlevel` | `02f071fc` | `dbf7affd` |
| `0x080637C6` | 24 | `menu_registry_records` | `ff` × 24 | `7f003902040000007f003a02040000007f003b0204000000` |
| `0x080F886C` | 4 | `step_epr` | `81c00b08` | `49e50308` |
| `0x080F8B18` | 4 | `step_flat` | `31720b08` | `25e10308` |
| `0x080F8D58` | 4 | `step_apnea` | `f5960b08` | `2de50308` |
| `0x080F92B0` | 4 | `step_snore` | `892f0b08` | `c9e40308` |

Plus the checksums of the two blocks that change (section 8).

### 6.1 The name of the mode — not changed

String 243, the text of option 2 of Mode, is left as the factory has it ("APAP" in the seven
languages). An earlier build of this patch renamed it to "APAP Löwenstein" (three more regions:
the record of the string at `0x080049F8`, its seven text pointers at `0x08020BE0` and the new text
in erased flash); that was taken out at the request of the owner of this project. The patch tool
of this build expects the factory bytes there and writes none.

### 6.2 `0x0803D800` — ten new strings

514 bytes in erased flash of the configuration block, laid out as the firmware's own string
tables are (section 3.6):

| Range | Content |
|---|---|
| `0x0803D800`–`0x0803D84F` | 10 directory records of 8 bytes: ids 29364 to 29373 |
| `0x0803D880`–`0x0803D8FF` | 8 index arrays of 16 bytes (7 languages) |
| `0x0803D920`–`0x0803D957` | 14 text pointers: raw indices 30612 to 30625 |
| `0x0803D980`–`0x0803DA01` | the texts, NUL-terminated UTF-8 |

| Id | Text | Used as |
|---|---|---|
| 29364 | APAP | name of RPO |
| 29365, 29366 | dyn, std | options 0 and 1 of RPO |
| 29367 | softPAP | name of RPH |
| 29368, 29369 | On, Off | options 0 and 1 of RPH: the records point at the index arrays of the factory strings "On" (`0x080153A0`) and "Off" (`0x08015390`), so they follow the language |
| 29370 | softPAP Level | name of RPW; translated (below) |
| 29371 to 29373 | 1, 2, 3 | options 0 to 2 of RPW |

| English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|
| softPAP Level | Niveau softPAP | softPAP-Stufe | Livello softPAP | Nivel softPAP | Nível softPAP | softPAP-niveau |

The first records and the beginning of the texts:

```
0803D800  04 00 00 00 80 d8 03 08 03 00 00 00 90 d8 03 08
0803D810  03 00 00 00 a0 d8 03 08 07 00 00 00 b0 d8 03 08
0803D820  04 00 00 00 a0 53 01 08 04 00 00 00 90 53 01 08
0803D830  0f 00 00 00 c0 d8 03 08 01 00 00 00 d0 d8 03 08
0803D880  94 77 94 77 94 77 94 77 94 77 94 77 94 77 00 00
0803D8C0  98 77 99 77 9a 77 9b 77 9c 77 9d 77 9e 77 00 00
0803D920  80 d9 03 08 85 d9 03 08 89 d9 03 08 8d d9 03 08
0803D980  41 50 41 50 00 64 79 6e 00 73 74 64 00 73 6f 66
```

### 6.3 `0x080088FA` … `0x0800892C` — the three variables

After the patch:

```
080088F4  07 00 00 00 08 01 b4 72 01 02 00 00 03 00 00 00 b5 72 00 00
08008908  07 00 00 00 08 01 b7 72 01 02 00 00 03 00 00 00 b8 72 00 00
0800891C  07 00 00 00 08 01 ba 72 01 03 00 00 07 00 00 00 bb 72 00 00
```

| Variable | Name | Values | Default |
|---|---|---|---|
| RPO `0x0239` | 29364 "APAP" | 0 dyn, 1 std | 1 (std) |
| RPH `0x023A` | 29367 "softPAP" | 0 On, 1 Off | 1 (Off) |
| RPW `0x023B` | 29370 "softPAP Level" | 0 "1", 1 "2", 2 "3" (number of options 2 → 3, mask `0x03` → `0x07`) | 1 (level 2) |

### 6.4 `0x0800AC8E` … `0x0800ACB8` — the EPR rows leave Mode APAP

The byte for Mode value 2 of the four records of section 3.5 goes from 1 to 0:

```
0800AC8A  32 02 01 01 00 00 00 00 00 00 00 00 00 01
0800AC98  33 02 01 01 00 00 00 00 00 00 00 00 00 01
0800ACA6  70 00 01 01 00 00 00 00 00 00 00 00 00 01
0800ACB4  34 02 01 01 00 00 00 00 00 00 00 00 00 01
```

The bytes for CPAP, AutoSet and AutoSet for Her stay 1.

### 6.5 `0x080637C6` — the new rows are shown in Mode APAP only

Three records are written where the registry ended (the terminator moves 24 bytes up, into erased
flash):

```
080637C6  7f 00 39 02 04 00 00 00 7f 00 3a 02 04 00 00 00 7f 00 3b 02 04 00 00 00
```

Variable `0x0239`, `0x023A` and `0x023B`, mask `0x00000004` (bit 2: Mode APAP). The container
`0x7F` is not one of the lists the base image fills from the registry, so the base image does not
create rows for these records itself; it only applies the mode mask to the variables. The rows are
created by the three hooks below. For softPAP Level the mask is only the first condition: the row
itself adds "softPAP is On" (section 7.3).

### 6.6 `0x08061FBA` — list capacity

```
08061FBA  4f 22        movs    r2, #0x4f        ->   08061FBA  52 22        movs    r2, #0x52
```

r2 is the capacity passed to the list constructor (`bl 0x08065358` at `0x08061FBE`): three more
slots for the three new rows.

### 6.7 `0x08062414`, `0x08062576`, `0x080625A6` — the menu hooks

```
08062414  9c f0 08 ff  bl      #0x80ff228       ->   08062414  db f7 5c fe  bl      #0x803e0d0
08062576  02 f0 89 fc  bl      #0x8064e8c       ->   08062576  db f7 b9 fd  bl      #0x803e0ec
080625A6  02 f0 71 fc  bl      #0x8064e8c       ->   080625A6  db f7 af fd  bl      #0x803e108
```

At each call r0 is the list and r1 the factory item just created. Each hook appends its new row
and then the factory item, through the routine the call went to before. The calling code is
otherwise untouched, and neither `scrollbar_add_item` nor the base image's hook is modified.

### 6.8 `0x080F886C`, `0x080F8B18`, `0x080F8D58`, `0x080F92B0` — the therapy entry points

The step entry of four method tables (section 3.2) now points at the injected routine (odd
addresses: Thumb code):

```
080F8B00  c1 71 0b 08 00 00 00 00 00 00 00 00 cd 71 0b 08 d3 71 0b 08 17 72 0b 08 25 e1 03 08
080F9298  23 2f 0b 08 00 00 00 00 00 00 00 00 2f 2f 0b 08 35 2f 0b 08 81 2f 0b 08 c9 e4 03 08
080F8D40  5d 96 0b 08 00 00 00 00 00 00 00 00 69 96 0b 08 71 96 0b 08 d9 96 0b 08 2d e5 03 08
080F8854  75 c0 0b 08 00 00 00 00 00 00 00 00 61 c3 0b 08 71 c3 0b 08 53 c4 0b 08 49 e5 03 08
```

| Entry | Was | Now |
|---|---|---|
| `0x080F8B18` | `0x080B7230` flattening step | `lw_flat_step` `0x0803E124` |
| `0x080F92B0` | `0x080B2F88` snore step | `lw_snore_step` `0x0803E4C8` |
| `0x080F8D58` | `0x080B96F4` apnea step | `lw_apnea_step` `0x0803E52C` |
| `0x080F886C` | `0x080BC080` EPR step | `lw_epr_step` `0x0803E548` |

No instruction of the four factory routines is changed; they are called from the injected ones.
The other entries of the tables (enter, exit) and the table of the sum module are not touched.

## 7. The payload

`payload/apaplow_code.bin` is 2572 bytes at `0x0803E000`–`0x0803EA0B`: code, then the method table
of the softPAP Level row and the constant tables. `payload/apaplow.lst` is the full disassembly,
`src/apaplow.c` the source.

### 7.1 Where it is

The configuration block (`0x08004000`–`0x0803FFFF`) is erased in its upper part in the factory
image. The later packages of this folder place their code there (see the README of *Auto Light*,
section 6.1). From the top down it now holds: the texts of all packages, the Auto Light code at
`0x0803FC00`, the Res Run Hours code at `0x0803FB00`, the KPAP code at `0x0803F400`, this code at
`0x0803E000`–`0x0803EA0B` and the new string tables at `0x0803D800`–`0x0803DA01` (below them, at
`0x0803D600`, v22h and v23h have the string of the Res Run Hours "Complete" window). Both ranges
are erased in the three input images (the patch tool checks it). It is ordinary flash, executed like
any other, and the block has its own checksum, which the patch tool recomputes.

### 7.2 Symbols

| Address | Symbol | What it is |
|---|---|---|
| `0x0803E000` | `quarter` | quarter of the pressure range |
| `0x0803E060` | `lw_active` | Mode setting == APAP |
| `0x0803E072` | `level_update_visible` | entry 12 of the softPAP Level row |
| `0x0803E09E` | `add_row` | creates one of the three rows and appends it |
| `0x0803E0D0` | `lw_hook_mask` | menu hook |
| `0x0803E0EC` | `lw_hook_epr` | menu hook |
| `0x0803E108` | `lw_hook_eprlevel` | menu hook |
| `0x0803E124` | `lw_flat_step` | therapy: flattening step, with `lw_titrate` inlined |
| `0x0803E4C8` | `lw_snore_step` | therapy: snore step |
| `0x0803E52C` | `lw_apnea_step` | therapy: apnea step |
| `0x0803E548` | `lw_epr_step` | therapy: relief step, with `lw_softpap` inlined |
| `0x0803E924` | `lw_level_vtable` | method table of the softPAP Level row: 2 header words and 31 entries |
| `0x0803E9A8`–`0x0803EA0B` | `N_STRONG`, `T_STRONG`, `N_FLAT`, `T_MILD`, `N_DOWN`, `T_DOWN`, `depth` | the tables of section 5 |

### 7.3 The menu routines

```
0803E09E  f8 b5        push    {r3, r4, r5, r6, r7, lr}
0803E0A0  05 46        mov     r5, r0              list
0803E0A2  1c 20        movs    r0, #0x1c
0803E0A4  0f 46        mov     r7, r1              variable id
0803E0A6  16 46        mov     r6, r2              1 for the softPAP Level row
0803E0A8  25 f0 58 fe  bl      #0x8063d5c          allocate 0x1C bytes
0803E0AC  04 46        mov     r4, r0
0803E0AE  60 b1        cbz     r0, #0x803e0ca      no memory: no row
0803E0B0  00 22        movs    r2, #0
0803E0B2  39 46        mov     r1, r7
0803E0B4  28 f0 d2 f9  bl      #0x806645c          factory constructor: option item edited in place
0803E0B8  0e b1        cbz     r6, #0x803e0be
0803E0BA  04 4b        ldr     r3, [pc, #0x10]     lw_level_vtable + 8
0803E0BC  23 60        str     r3, [r4]            softPAP Level: the table with entry 12 replaced
0803E0BE  21 46        mov     r1, r4
0803E0C0  28 46        mov     r0, r5
0803E0C2  bd e8 f8 40  pop.w   {r3, r4, r5, r6, r7, lr}
0803E0C6  26 f0 e1 be  b.w     #0x8064e8c          scrollbar_add_item
0803E0CA  f8 bd        pop     {r3, r4, r5, r6, r7, pc}
```

```
0803E0D0  38 b5        push    {r3, r4, r5, lr}
0803E0D2  00 22        movs    r2, #0
0803E0D4  04 46        mov     r4, r0
0803E0D6  0d 46        mov     r5, r1
0803E0D8  40 f2 39 21  movw    r1, #0x239
0803E0DC  ff f7 df ff  bl      #0x803e09e          row APAP
0803E0E0  29 46        mov     r1, r5
0803E0E2  20 46        mov     r0, r4
0803E0E4  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803E0E8  c1 f0 9e b8  b.w     #0x80ff228          the previous target of the call: appends Mask
0803E0EC  38 b5        push    {r3, r4, r5, lr}
0803E0EE  00 22        movs    r2, #0
0803E0F0  04 46        mov     r4, r0
0803E0F2  0d 46        mov     r5, r1
0803E0F4  40 f2 3a 21  movw    r1, #0x23a
0803E0F8  ff f7 d1 ff  bl      #0x803e09e          row softPAP
0803E0FC  29 46        mov     r1, r5
0803E0FE  20 46        mov     r0, r4
0803E100  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803E104  26 f0 c2 be  b.w     #0x8064e8c          appends the EPR item
0803E108  38 b5        push    {r3, r4, r5, lr}
0803E10A  01 22        movs    r2, #1
0803E10C  04 46        mov     r4, r0
0803E10E  0d 46        mov     r5, r1
0803E110  40 f2 3b 21  movw    r1, #0x23b
0803E114  ff f7 c3 ff  bl      #0x803e09e          row softPAP Level, with its own table
0803E118  29 46        mov     r1, r5
0803E11A  20 46        mov     r0, r4
0803E11C  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803E120  26 f0 b4 be  b.w     #0x8064e8c          appends the EPR Level item
```

Entry 12 of the softPAP Level row:

```
0803E072  38 b5        push    {r3, r4, r5, lr}
0803E074  04 7c        ldrb    r4, [r0, #0x10]     flag byte before
0803E076  05 46        mov     r5, r0
0803E078  30 f0 26 fa  bl      #0x806e4c8          factory entry 12: bit 4 = visibility of the variable
0803E07C  40 f2 3a 20  movw    r0, #0x23a
0803E080  24 09        lsrs    r4, r4, #4
0803E082  28 f0 a0 ff  bl      #0x8066fc6          softPAP (0 = On)
0803E086  20 b1        cbz     r0, #0x803e092
0803E088  00 22        movs    r2, #0
0803E08A  10 21        movs    r1, #0x10
0803E08C  28 46        mov     r0, r5
0803E08E  30 f0 10 fa  bl      #0x806e4b2          Off: clear bit 4
0803E092  2b 7c        ldrb    r3, [r5, #0x10]
0803E094  84 ea 13 10  eor.w   r0, r4, r3, lsr #4
0803E098  00 f0 01 00  and     r0, r0, #1          1 if bit 4 changed
0803E09C  38 bd        pop     {r3, r4, r5, pc}
```

The method table at `0x0803E924` is a copy of the factory table (`0x080F2BB0`: two header words,
then the 31 entries that the object points at, `0x080F2BB8`) with this one entry replaced. The
factory table and the copy, entries 9 to 15:

```
080F2BDC  01 63 06 08 87 d3 06 08 c3 e4 06 08 c9 e4 06 08 01 e5 06 08 0b e5 06 08 c7 d5 06 08
0803E950  01 63 06 08 87 d3 06 08 c3 e4 06 08 73 e0 03 08 01 e5 06 08 0b e5 06 08 c7 d5 06 08
```

The build compares the other 32 words with the image. The object keeps the factory pointer to the
second table of the class (the dial interface at offset `0x14`), which the constructor sets.

### 7.4 The therapy entry points

Each one begins by testing the mode and, when it is not APAP, jumps to the factory routine with
the registers as they came:

```
0803E060  08 b5        push    {r3, lr}
0803E062  40 f2 0d 20  movw    r0, #0x20d
0803E066  28 f0 ae ff  bl      #0x8066fc6          variable_get_by_id(Mode)
0803E06A  83 1e        subs    r3, r0, #2
0803E06C  58 42        rsbs    r0, r3, #0
0803E06E  58 41        adcs    r0, r3              1 when the value is 2
0803E070  08 bd        pop     {r3, pc}
```

```
0803E52C  08 b5        push    {r3, lr}
0803E52E  7b f0 e1 f8  bl      #0x80b96f4           factory apnea step
0803E532  ff f7 95 fd  bl      #0x803e060           Mode APAP?
0803E536  18 b1        cbz     r0, #0x803e540
0803E538  02 4b        ldr     r3, [pc, #8]
0803E53A  00 22        movs    r2, #0
0803E53C  c3 f8 a4 22  str.w   r2, [r3, #0x2a4]     float 0x2B = 0
0803E540  08 bd        pop     {r3, pc}
```

```
0803E4C8  70 b5        push    {r4, r5, r6, lr}
0803E4CA  2d ed 02 8b  vpush   {d8}
0803E4CE  04 46        mov     r4, r0
0803E4D0  ff f7 c6 fd  bl      #0x803e060           Mode APAP?
0803E4D4  30 b9        cbnz    r0, #0x803e4e4
0803E4D6  bd ec 02 8b  vpop    {d8}
0803E4DA  20 46        mov     r0, r4
0803E4DC  bd e8 70 40  pop.w   {r4, r5, r6, lr}
0803E4E0  74 f0 52 bd  b.w     #0x80b2f88           no: the factory snore step, nothing else
0803E4E4  10 4e        ldr     r6, [pc, #0x40]
0803E4E6  20 46        mov     r0, r4
0803E4E8  06 f2 4c 55  addw    r5, r6, #0x54c
0803E4EC  95 ed 00 8a  vldr    s16, [r5]            float 0xD5 before
0803E4F0  74 f0 4a fd  bl      #0x80b2f88           factory snore step
0803E4F4  d5 ed 00 7a  vldr    s15, [r5]
0803E4F8  f4 ee c8 7a  vcmpe.f32 s15, s16
0803E4FC  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
0803E500  0d dd        ble     #0x803e51e           not raised: no snoring breath
0803E502  d6 f8 7c 32  ldr.w   r3, [r6, #0x27c]     state word (float slot 0x21)
0803E506  03 f4 7f 02  and     r2, r3, #0xff0000
0803E50A  b2 f5 25 0f  cmp.w   r2, #0xa50000
0803E50E  06 d1        bne     #0x803e51e
0803E510  c3 f3 85 12  ubfx    r2, r3, #6, #6
0803E514  3f 2a        cmp     r2, #0x3f
0803E516  1c bf        itt     ne
0803E518  40 33        addne   r3, #0x40            one more snoring breath
0803E51A  c6 f8 7c 32  strne.w r3, [r6, #0x27c]
0803E51E  bd ec 02 8b  vpop    {d8}
0803E522  00 23        movs    r3, #0
0803E524  2b 60        str     r3, [r5]             float 0xD5 = 0
0803E526  70 bd        pop     {r4, r5, r6, pc}
```

```
0803E548  f8 b5        push    {r3, r4, r5, r6, r7, lr}
0803E54A  2d ed 02 8b  vpush   {d8}
0803E54E  05 46        mov     r5, r0
0803E550  ff f7 86 fd  bl      #0x803e060           Mode APAP?
0803E554  30 b9        cbnz    r0, #0x803e564
0803E556  bd ec 02 8b  vpop    {d8}
0803E55A  28 46        mov     r0, r5
0803E55C  bd e8 f8 40  pop.w   {r3, r4, r5, r6, r7, lr}
0803E560  7d f0 8e bd  b.w     #0x80bc080           no: the factory EPR step, nothing else
0803E564  bb 4c        ldr     r4, [pc, #0x2ec]
0803E566  00 26        movs    r6, #0
0803E568  28 46        mov     r0, r5
0803E56A  94 ed a7 8a  vldr    s16, [r4, #0x29c]    relief term of the previous pass
0803E56E  6e 75        strb    r6, [r5, #0x15]      factory EPR state: off
0803E570  7d f0 86 fd  bl      #0x80bc080           factory step, its "off" branch
0803E574  40 f2 3b 20  movw    r0, #0x23b
0803E578  28 f0 25 fd  bl      #0x8066fc6           softPAP Level (option 0, 1, 2)
0803E57C  05 46        mov     r5, r0
0803E57E  40 f2 3a 20  movw    r0, #0x23a
0803E582  28 f0 20 fd  bl      #0x8066fc6           softPAP (0 = On)
0803E586  08 b9        cbnz    r0, #0x803e58c
0803E588  02 2d        cmp     r5, #2
0803E58A  04 d9        bls     #0x803e596           On and a valid option: softPAP
0803E58C  c4 f8 04 61  str.w   r6, [r4, #0x104]     otherwise: clear the softPAP state, term stays 0
0803E590  bd ec 02 8b  vpop    {d8}
0803E594  f8 bd        pop     {r3, r4, r5, r6, r7, pc}
```

`lw_flat_step` begins the same way (`b.w 0x080B7230` when the mode is not APAP) and continues with
the rules of section 5.1; `lw_epr_step` continues at `0x0803E596` with those of sections 5.2 and
5.3.

### 7.5 Firmware routines called

| Address | Routine |
|---|---|
| `0x08063D5C` | allocator used by the list builder |
| `0x0806645C` | constructor of an option item edited in place |
| `0x08064E8C` | `scrollbar_add_item` |
| `0x0806E4C8` | entry 12 of a variable row: update the visibility bit |
| `0x0806E4B2` | set or clear bits of the flag byte of an item |
| `0x08066FC6` | `variable_get_by_id` |
| `0x080B7230`, `0x080B2F88`, `0x080B96F4`, `0x080BC080` | the four factory steps |
| `0x080FF228` (base), `0x0805FB54` (v22h), `0x0803FA68` (v23h) | previous target of the call at `0x08062414` |

### 7.6 RAM used

No RAM is allocated for the therapy. The state is packed in three working words of the therapy
arrays that no factory code reads:

| Word | Address | Content |
|---|---|---|
| integer `0x08` | `0x2000E770` | pressure response: last pass seen, epoch number, event count, place in the step cycle, quiet epochs, last values of the two event counters |
| float slot `0x21` | `0x2000E9CC` | pressure response: flow-limited breaths, snoring breaths and snore steps of the epoch, flags (the epoch is not quiet; the first epoch is over; a step down has been taken since the last epoch that was not quiet), and the mark `0xA5` that says the words hold a state |
| integer `0x41` | `0x2000E854` | softPAP: phase, passes in the phase, expected expiration, passes without flow, valid bit |

The same three words are used by the *KairosPAP* package (only in Mode CPAP and Mode AutoSet) and
by the *Ramp Auto* package (only in the running modes 4, 5, 6 and 9, none of which is the AutoSet
one). Each user marks and checks its own state, and no two of them act in the same mode. The
pressure-response state starts again when more than 0.5 s passed since the last call (therapy was
stopped) or when the mark is missing; the time of the last call is kept modulo 40.96 s.

The three menu rows take 3 × 0x1C bytes from the list builder's allocator and 3 × 52 bytes of
window memory (section 3.7).

## 8. Checksums

Two of the three blocks of the image change. Each block ends with a CRC-16/CCITT over the block,
stored so that the CRC of the whole block is zero.

| Block | Range | Checksum at | Before → after |
|---|---|---|---|
| Configuration | `0x08004000`–`0x0803FFFF` | `0x0803FFFE` | `dbb8` → `6472` |
| Code | `0x08040000`–`0x080FFFFF` | `0x080FFFFE` | `54fa` → `8be9` |

## 9. Testing

Nothing was written to a device. Everything below was run on a PC.

### 9.1 The therapy routines, in Unicorn (`tools/unit_test_apaplow.py`)

```
python tools/unit_test_apaplow.py <image>
```

The test executes the four injected step routines **from the image**, pass by pass, in a CPU
emulator, and compares every pass with a reference model written separately in Python
(`RefTitration`, `RefSoftPap` in the test). The four factory steps and `variable_get_by_id` are
replaced by stand-ins that the test drives: they say which mode is set, raise a component when the
scenario has a snoring or flow-limited breath, and advance the event counters. Pressures are
printed in hPa above the minimum. The softPAP level is given to the routine the way the setting
stores it (option 0, 1, 2 for level 1, 2, 3).

| Scenario (Min 6, Max 16 hPa unless said) | Result |
|---|---|
| Control: Mode CPAP, AutoSet, AutoSet for Her, ASV | only the factory routine runs (one call each); 0 bytes of RAM changed |
| Apnea every 40 s, dyn and std; hypopnea every 40 s | steps at 160 s (+1.5), 200 s (+1.5), 280 s (+1.0), 320 s (+1.0); none at 240 s and 360 s |
| Apnea, Max 20 | +1.5, +1.5, +1.5, +1.0, +1.0, +0.5 and stop at 13.0 hPa |
| Snoring, dyn | steps at 145.6, 169.6, 269.6, 293.6 and 393.6 s |
| Snoring, std | one step, at the end of the epoch |
| Flow limitation, dyn and std | +0.5 at the end of each epoch (lowest quarter) |
| Flow limitation, Max 8 (range 2), dyn | +0.5, +0.5, +0.2, +0.2, +0.2, then none |
| Flow limitation, Max 8, std | +0.5, then none |
| No events, starting from 11.0 | −0.5 at 496 s (three quiet epochs), then −0.25 at 744 s and at 992 s (every second epoch) |
| No events, starting from 14.0 | −1.0 at 496 s, then −0.5 at 620 s and at 744 s (every epoch) |
| Factory hold (integer `0x76` not 0) | nothing added, state cleared |
| softPAP level 1 at 6 / 10 / 16 hPa | −1.0 / −1.3 / −1.6 in expiration, 0 in inspiration |
| softPAP level 2 at 6 / 10 / 16 hPa | −2.0 / −2.5 / −3.0, 0 in inspiration |
| softPAP level 3 at 6 / 10 / 16 hPa | −2.0 / −2.5 / −3.0 in expiration, +1.0 in inspiration at all three |
| softPAP level 3 at 10 hPa with Max Pressure 10 hPa | still +1.0 in inspiration |
| softPAP level 3 at 19.2 hPa | +1.0 in inspiration (the limit is 21.0 cmH₂O) |
| softPAP level 3 at 20.0 cmH₂O (19.61 hPa), the highest pressure of the mode | the increase is held to the room below 21.0 cmH₂O (+0.98 hPa) |
| softPAP level 3 at 10 hPa, shape (inspiration of 1.6 s) | +1.00 at 0.4 s and at 0.8 s, +0.10 at 1.5 s: falling at 1.30 hPa per second |
| softPAP level 2 at 4.5 hPa | −0.58 (the floor) |
| softPAP Off with level 2 and with level 3 stored | 0 throughout |
| softPAP On with a stored value outside the three options | 0 throughout |

The largest difference between the image and the model in any pass of any scenario is 0.00000.
The dyn snore times and the apnea series are the ones measured when the P28 firmware itself was
run. All checks pass on the three patched images (base + this patch, v24, v25), with identical
output. An image without the patch is reported as such: the four table entries hold the factory
routines and there is nothing to run.

What this test does not show: that the ResMed detectors raise their components and counters the
way the stand-ins do (section 9.4).

### 9.2 Emulator (screenshots in `screens/`)

The three patched images of this build were run headless in the project's STM32 emulator, driven
by scripted dial and key presses: six runs, none reported a fault. The emulator has no patient:
there is no flow, so these runs show the menu and that the new routines are called, not the
pressure response (section 9.4). At the owner's request only the runs that the changes of this
build could affect were repeated; what was kept from the runs of the earlier build is said below.

**The Settings list in Mode APAP** (v25; clinical menu, Settings, Mode set to the third option,
then the dial turned down one step at a time):

| What the screen shows | Screenshot |
|---|---|
| Mode **APAP**, Max Pressure 20.0, Min Pressure 4.0, **APAP** std, Mask Full Face | `01` |
| …, Comfort (header), Ramp Time Off, **softPAP** Off (selected) | `02` |
| one step further: Accessories (header) selected, right below softPAP; there is no softPAP Level row and no EPR row | `03` |

The same run on v24 gives the same ten screenshots, byte for byte (`13`, `14`). The base image
shows the same rows with the same values (`12`); its screenshots are not byte-identical to those
of v25 because its list is shorter (it has none of the rows of the other packages), which changes
the scroll bar. Apart from the Mode row, which now reads "APAP", the v25 screenshots of the list
are byte for byte those of the earlier build.

**Editing the rows** (v25):

| Key | What the screen shows afterwards | Screenshot |
|---|---|---|
| dial pressed on softPAP | the value Off in a white box: the row is being edited | `04` |
| one step counter-clockwise | On in the box | `05` |
| dial pressed | softPAP On, stored | `06` |
| one step down | a new row below it, **softPAP Level** 2, selected | `07` |
| dial pressed | the value 2 in a white box | `08` |
| one step clockwise | 3 in the box | `09` |
| dial pressed | softPAP Level 3, stored | `10` |
| dial pressed on APAP | std in a white box | `15` |
| one step clockwise, dial pressed, dial pressed again, one step counter-clockwise | dyn in the box (the step clockwise changed nothing: std is the last option and the options do not wrap) | `16` |
| dial pressed | APAP dyn, stored | `17` |

Kept from the earlier build (same menu code, byte for byte): three steps counter-clockwise on
softPAP Level from 2 stop at 1 (`18`); the row offers 1, 2 and 3.

**Therapy** (v25). Mode APAP, softPAP On, softPAP Level 3 set as above, then Home and Start (`11`).
The emulator counted how often some instructions were executed during the therapy (about 5.8 s of
machine time):

| Instruction counted | APAP, softPAP 3 (v25) |
|---|---|
| `0x080BC080`, factory EPR step | 578 |
| `0x080B7230`, `0x080B2F88`, `0x080B96F4`, factory flattening, snore and apnea steps | 58 each |
| `0x0803E5E4`, in the softPAP code: the check of the stored expiration estimate, reached once the state word is valid | 577 |

- In Mode APAP the softPAP code runs on every pass. Its state word (integer `0x41`) at the end of
  the run is `0xFFCFA908`: valid, no breathing phase, 511 passes without flow; the relief term is 0
  and the pressure command 4.0, as expected without a patient. The stored settings read back as
  Mode 2, softPAP On, softPAP Level option 2 (level 3).
- During this run the factory code held the automatic pressure at the minimum (integer `0x76`
  is 1 without breathing), so the pressure-response rules of section 5.1 were not reached in the
  emulator: their state words are 0. They were run in Unicorn (section 9.1).

**Not repeated on this build.** The comparison of Mode AutoSet with and without the patch
(`19`, `20`: on the earlier v25 none of the Mode-APAP instructions was executed, the factory steps
were called the same number of times as in v23h and every therapy variable had the same value),
the window memory (bytes free after start-up, allocator context `0x6800B0C8`: v22h 808 → v24 652;
v23h 496 → v25 340; the rows are the same in this build) and the other packages in v25 (the Res
Run Hours row, its page and its Complete window, `21`). In this build the code that decides
whether the mode is APAP and the three menu routines are byte for byte those of the earlier
build, and the Unicorn control of section 9.1 was run again on the three images.

### 9.3 Package checks

- `apply_patch.py`: for the three variants, applying to the input gives the output with the
  expected SHA-1, and reverting the output gives the input back.
- `src/build_payload.py`: recompiling `src/apaplow.c` gives a payload identical to the stored one
  for each variant; the three hook instructions and the four table pointers computed from the
  symbol map match `patch.json`.
- `tools/check_stack.py`: the injected ranges are erased in the three inputs; no region lies in
  the airbreak-plus payload area or in the ranges reserved by the other packages; no region
  overlaps a region of the packages each input was built with, except the sites that are shared on
  purpose: the descriptor bytes of RPO / RPH / RPW and the mode-table bytes (written before by the
  *Base iVAPS+AutoEPAP* package, with the values this patch expects as "before"), the list
  capacity, the call at `0x08062414` and the end of the registry.
- `tools/check_readme.py`: every address / bytes pair and every table row of this file matches the
  images.

### 9.4 Not tested

- **A real device.** Nothing was flashed.
- **Real breathing.** The emulator has no patient: no flow, no apneas, no snoring. The pressure
  response and the softPAP waveform were run only in the unit test, with scripted events and a
  scripted flow.
- **The ResMed detectors as event sources.** That the counters CAC and HYC advance once per scored
  event during therapy, and that the factory snore and flattening steps raise their components
  once per affected breath, is taken from reading the factory code. If a factory step raises its
  component on several passes of one breath, that breath is counted several times and the response
  is faster than intended.
- **The pressure at the mask.** The relief term goes through the factory pressure command and the
  blower control; how closely the blower follows a drop of 0.35 hPa per 10 ms was not measured.
- **Level 3 as a therapy.** Its values were measured on the recordings of one prisma 20A; they were
  not read from the manufacturer's code.
- **The pace of the decrease on a patient.** It is the pace measured on that machine, tied here to
  the ResMed detectors through this patch's own definition of a quiet epoch.
- Languages other than English were not displayed in the emulator.

## 10. Notes

- **Not a medical device modification to rely on.** The response rules were read from another
  manufacturer's firmware and attached to different detectors; the combination has not been
  validated by anybody.
- softPAP level 3 uses values measured on a prisma 20A (section 5.3). They are the constants
  `BOOST`, `BOOST_HOLD`, `INSP_FALL` and `CEILING` in `src/apaplow.c`, with the level 2 depths.
- **With softPAP level 3 the inspiratory pressure passes the Max Pressure setting by up to
  1.0 hPa** (never above 21.0 cmH₂O). Levels 1 and 2 never raise the pressure.
- The pace of the decrease is in `FIRST_DOWN` and `N_DOWN` in `src/apaplow.c`.
- In Mode APAP the patient's My Options no longer shows Pressure Relief.
- The stored EPR settings (EPR, EPR Type, EPR Level) are not changed by the patch. They are ignored
  in Mode APAP and apply again as they were when another mode is chosen.
- A machine that already ran one of these images starts with APAP = std, softPAP = Off and, once
  softPAP is switched On, softPAP Level = 2.
- The apnea ceiling of 13.0 hPa applies to apnea and hypopnea steps only; snoring and flow
  limitation can raise the therapy pressure up to Max Pressure.
- Restore Defaults is expected to set the three variables to their default (1) like any other
  stored setting; this was not exercised.

## 11. Rebuilding the payload

```
python src/build_payload.py
```

needs `arm-none-eabi-gcc` (12.2 was used) and `arm-none-eabi-objcopy` on the path. It compiles
`src/apaplow.c` once per variant (the variants differ only in the address the Mask hook continues
to), compares the result with `payload/apaplow_code.bin` of each folder, and checks the three hook
instructions and the four table pointers of each `patch.json`.

## 12. The v22h and v23h variants (`from_v22h/`, `from_v23h/`)

Same 23 regions, same payload address. What differs:

| | base | v22h → v24 | v23h → v25 |
|---|---|---|---|
| Previous target of the call at `0x08062414` (the payload jumps to it) | `0x080FF228` | `0x0805FB54` | `0x0803FA68` |
| Bytes of that call before the patch | `9cf008ff` | `fdf79efb` | `ddf728fb` |
| Payload SHA-1 | `a3dadd24…` | `4c38da90…` | `8cd82963…` |
| List capacity at `0x08061FBA` | 79 → 82 | 81 → 84 | 82 → 85 |
| End of the registry (three new records at) | `0x080637C6` | `0x080637CE` | `0x080637D6` |
| Configuration block checksum | see section 8 | `89bb` before, `fd3c` after | `26ca` before, `8174` after |
| Code block checksum | see section 8 | `91ad` before, `28ce` after | `2495` before, `2a51` after |
| Window memory free after start-up, before → after | 5696 → 5540 | 808 → 652 | 496 → 340 |

In v23h the call at `0x08062414` goes to the Mask hook of the *KairosPAP* package (which adds the
KPAP row), in v22h to the hook of an earlier package; in both the new APAP row is appended first
and that hook runs afterwards, unchanged.

## 13. Every address of the feature

**Flash written**

| Address | What |
|---|---|
| `0x080088F4`, `0x08008908`, `0x0800891C` | descriptors of RPO, RPH, RPW (9 bytes changed in all) |
| `0x0800AC8E`, `0x0800AC9C`, `0x0800ACAA`, `0x0800ACB8` | Mode APAP byte of the EPA, EPX, EPR, EPT records |
| `0x0803D800`–`0x0803DA01` | new string records, index arrays, pointers, texts |
| `0x0803E000`–`0x0803EA0B` | payload |
| `0x08061FBA` | list capacity |
| `0x08062414`, `0x08062576`, `0x080625A6` | menu hooks |
| `0x080637C6`–`0x080637DD` | three registry records |
| `0x080F886C`, `0x080F8B18`, `0x080F8D58`, `0x080F92B0` | step entries of the EPR, flattening, apnea and snore modules |
| `0x0803FFFE`, `0x080FFFFE` | block checksums |

**Factory code and data referred to, not changed**

| Address | What |
|---|---|
| `0x080B7230`, `0x080B2F88`, `0x080B96F4` | flattening, snore and apnea steps |
| `0x080B9C54`, `0x080BA092` | sum of the components and its limits |
| `0x080BC080`, `0x080BC992` | EPR step; final pressure command |
| `0x080A0840`, `0x080A082A` | getters of the therapy integer and float variables |
| `0x08076858`, `0x08066D72` | reader of the factory mode table; `variable_set_visible` |
| `0x0800AC44` | factory mode table (49 records of 14 bytes) |
| `0x08004260`, `0x0801FAD0` | string directory; raw table of text pointers |
| `0x0806D0CA` | text of a string id |
| `0x0807BD02` | assignment of the window memory (36500 bytes at `0x680000C0`) |
| `0x080750D6` | fatal-error loop reached when a window cannot be created |
| `0x0806645C`, `0x080F2BB8` | constructor and method table of the option item edited in place |
| `0x080662BA`, `0x08066300`, `0x080664B6`, `0x08066500`, `0x0806632C` | its methods: press, turn, step, text, store |
| `0x0806E4C8`, `0x0806E4B2` | entry 12 of a variable row; flag byte setter |
| `0x0806510C` | list refresh: calls entry 12 of every item |
| `0x08065D54`, `0x080F3714` | option item with a page and its method table |
| `0x08064E8C` | `scrollbar_add_item` |

**RAM**

| Address | What |
|---|---|
| `0x2000E750`, `0x2000E948` | therapy integer and float variables |
| `0x2000E770`, `0x2000E9CC`, `0x2000E854` | state words (integer `0x08`, float slot `0x21`, integer `0x41`) |
| `0x2000E9E8`, `0x2000E9EC`, `0x2000E9F4`, `0x2000E9FC` | float `0x28` automatic pressure, `0x29` relief term, `0x2B` apnea component, `0x2D` therapy pressure |
| `0x2000EBD0`, `0x2000EC9C` | float `0xA2` flattening component (in Mode APAP: the pressure above the minimum), float `0xD5` snore component |
| `0x680000C0`, `0x6800B0C8` | window memory and its allocator context |
