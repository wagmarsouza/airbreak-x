# Mode APAP F&P (auto-adjusting pressure after the SleepStyle+ Auto, with SensAwake) for SX567-0401 ASV

## Revision 2026-12-12: SensAwake in four modes, a fix to the descent, KPAP in the other modes

This revision replaces the build of 2026-11-23. `patch.json`, `payload/`, `src/` and `tools/` of both variants are
those of this revision. The pressure rules of Mode APAP F&P are unchanged.

### What changed

1. **SensAwake in four modes (2026-11-29).** The row **SensAwake** (Off / On) is offered in Mode AutoSet, AutoSet for
   Her and APAP as well as in Mode APAP F&P, with one choice for each mode, and it is now born **Off** (it was born
   On). In the three added modes the engine of this package runs only its wake detector and the SensAwake state
   machine on top of the pressure components of the mode (float variables 0xA2 + 0xD5 + 0x2B): it writes nothing of
   the mode, and at the end of a SensAwake descent the pressure goes back to where the law of the mode has it (in
   Mode APAP F&P it goes back to the minimum pressure). The pressure of a descent is the Start Pressure, and the
   Start Pressure row is shown while SensAwake is On. With SensAwake Off no state word is written in those modes.
   One choice per mode without a new variable: the row edits variable `0x0099`, and the four choices are kept in
   bits 1 to 4 of variable `0x0098` (bit 0 is the mark of Mode APAP F&P), swapped when the Mode page stores a mode.
   The routines of the menu rows moved to a second block of factory-erased flash, `0x08023800`–`0x08023B0B`.
   Limit: a Mode changed by something other than the Mode page does not swap the choice.
2. **A defect of the descent, fixed (2026-11-29).** The routine that sums the components held the floor at 4 cmH2O:
   with a minimum pressure of 4 and the pressure at 7, a SensAwake descent stood still for 83 s and then dropped at
   once. The builds up to 2026-11-23 have this defect.
3. **KPAP in Mode APAP and AutoSet for Her (variant `from_v26` only).** As before, on an input that has the
   KairosPAP package the comfort layer of that package also acts in those two modes (`src/kpap_modes.c`, with the
   layer itself copied unchanged into `src/kpap_step.inc`). Since 2026-11-29 that layer follows the breath with no
   clock, and since 2026-12-05 the expiratory line of the SD card is lowered on every pass while KPAP follows the
   breathing (`km_epr_step`), so the line the card draws is continuous. Until 2026-12-05 KPAP gave nothing in Mode
   APAP while softPAP was On, and no menu showed it; that is no longer decided here: the rule "one comfort layer at
   a time, the last setting wins" lives in the KairosPAP package (KPAP against EPR) and in the APAP Lowenstein
   package (KPAP against softPAP), and both read the Mode mask of the KPAP row's registry record, which this
   package widens from `0x00000003` to `0x00000807` (APAP and AutoSet for Her added).

### Input images, and what this patch needs from airbreak-plus

No variant can be applied to a factory image; `apply_patch.py` refuses any input whose SHA-1 is not the expected
one. From a factory image the shortest path is:

| Step | SHA-1 |
|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | `98a675133feb75e37688c1d77f6034cd34147114` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the option set that produces it. What this patch uses of it:

| From airbreak-plus | Used here for |
|---|---|
| `patch-custom-settings`: the custom-menu registry (records of 8 bytes from `0x0806377E`) | one new record shows the SensAwake row in AutoSet, APAP and AutoSet for Her |
| `patch-custom-settings`: the reclaimed Reminder numeric variables | RCF (`0x0098`) holds the mark and the four choices, RCM (`0x0099`) the choice being shown |
| the Mode list of the base image | the new Mode option is added to it and the page is reordered |

A factory image patched with a smaller airbreak-plus option set was not tried. All the other routines called are
factory code of SX567-0401.

### Variants and output images

| Variant | Input → output | Regions | Output SHA-1 |
|---|---|---|---|
| `.` | base `60d7846b…` → base + APAP F&P | 17 (4815 bytes) | `98a675133feb75e37688c1d77f6034cd34147114` |
| `from_v26/` | v26 `21de25a6…` → the image the *HFT* package takes | 20 (6481 bytes) | `737f78435a1dd2b5c766b8b111d2efc03999698a` |

Code: `payload/apapfp_code.bin` at `0x0803BF80` (3720 bytes in `.`, 5356 in `from_v26/`) and, new,
`payload/apapfp_second_area.bin` at `0x08023800` (780 bytes). (v26 changed because the packages before it were
revised.)

### What was run on this revision

* `apply_patch.py`: apply and revert give the output and the input image of each variant, byte for byte.
* `src/build_payload.py`: the two blocks of each variant rebuilt from the sources equal the stored ones; the hook
  instructions and the method pointers equal `patch.json`.
* `tools/check_stack.py`: no injected byte shared with any package of the chain behind each variant.
* `tools/unit_test_apapfp.py` (Unicorn): ALL PASSED on both output images, 80 checks on the variant `.` and 107
  on `from_v26/` (the second with its symbol file and its input image, which adds the checks of KPAP in the other
  modes and of the menu routines).
* On the output of `from_v26/`, in Unicorn with the factory EPR routine and the factory final-pressure routine
  running: softPAP 3 end to end, 15 of 15 checks; the two pressure lines of the SD card, 18 of 18; the rule between
  KPAP, EPR and softPAP (one comfort layer at a time, the last setting wins), 102 of 102, with the build of
  2026-12-05 as a control (there EPR and KPAP added up and softPAP silenced KPAP). The scripts of this point use
  this package's test harness but are not part of this folder.
* In the emulator, without a window, on the author's own build of the chain (made from these same sources, with one
  more step right after this package that is not part of this collection): the frames of three walks through the
  Settings list and into therapy (65 frames) are the same as before this revision except the three that show a
  row added by that extra step. The images of this folder themselves were not run in the emulator.
* `tools/check_readme.py` does not pass on this file: it also checks the byte listings written for earlier builds.

Not tested: any device. The rules of Mode APAP F&P were measured on recordings of one Fisher & Paykel SleepStyle+
Auto and judged on nights not used to find them: the pressure law agreed with the device on 94.0 % of the decisions
and the wake detector on 82.9 % (92.0 % when the device's own wake marks are given), below the 95 % this project
asks for. That detector now also acts in three more modes, where there is no original to compare with. This is a
reconstruction; it is not the proprietary algorithm.

> **State of this document.** Everything below this section was written for the builds of 2026-11-23 and earlier.
> Where it gives the SHA-1 of an output image, checksums, region counts, sizes or byte listings of the payload, or
> describes SensAwake as a row of Mode APAP F&P only, born On, this section is the one that holds.

## Revision 2026-11-23: the value of the SensAwake row follows the language

**Fixed.** The SensAwake row showed the English words "On" / "Off" in every language (in Portuguese "SensAwake  On",
while the factory rows of the same list read "Lig" / "Desl"). The payload took those texts with the firmware routine at `0x0806D0CA`, which always returns the text of the first
language (English). It now calls `0x0806D09E`, the routine the factory code uses for the text of an option, which
returns the text of the language in use. Only the target of the calls changed: same size, same addresses, same
regions. The defect was found on the Mode HFT package (a Mode row that read "HFT" in Portuguese instead of "TAF")
and the same call was then found here.

No change to the law. Both variants are rebuilt; `from_v26` also because its input changed (the PCV package got the
same correction).

| Variant | Input (SHA-1) | Output before | Output now |
|---|---|---|---|
| `.` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` | `2bc97b16...` | `2802bbcd1b15be34977ad988c0aa0c8dbe94c51f` |
| `from_v26` (-> v27) | `f0d75233acd7d6611d4553d1f400f58fd327ba1f` (was `055ff219...`) | `c0c7c30ac5c7900b21faf0ac956e390789b4cd7a` | `20c7dbaf5345af4e0c9835489508cb6cb6d19987` |

Payload: `.` 3768 bytes at 0x0803BF80-0x0803CE37, SHA-1 `09b42ec6e3a7234f8414ea43c8c6569057d27c13`, 16 regions,
4083 bytes; `from_v26` 5576 bytes at 0x0803BF80-0x0803D547, SHA-1 `b34767ce4eca830030e7079f4ae4b228a9022086`,
19 regions, 5921 bytes.

**Checked** (a summary, not the full test set of this package): apply / revert on both variants;
`src/build_payload.py` (payload identical); `tools/check_stack.py`; `tools/unit_test_apapfp.py` on the new v27,
68 checks, all passed. On screen, in the machine emulator, on the last image of the chain (v29, `4906ee7d...`), Mode
APAP F&P: English "SensAwake  On", French "On" (the French text of the firmware is "On"), Spanish "Ence", Portuguese
"Lig". German, Italian and Dutch cannot be selected on the emulated machine. Not run: any device. Conformity of this
algorithm is unchanged.

> **State of this document.** This section is the newest and describes the files of the package as they are now;
> the sections below it were written for earlier builds. Where they give the SHA-1 of an output image, its
> checksums, the SHA-1 of a payload, or the address of the firmware routine that returns the text of a string
> (`0x0806D0CA` there), the numbers of this section are the ones that hold. `src/build_payload.py` and
> `tools/check_stack.py` pass on every variant.


## Revision 2026-11-22 c

No change to the APAP F&P code or law. The `from_v26` variant is rebuilt because its input image changed (APAP
Lowenstein, third build of the day); the pass routines it chains to are read from the image (flattening step now
0x0803E001).

| Variant | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| `.` | `60d7846b...` | `2bc97b16...` (unchanged) |
| `from_v26` (-> v27) | `055ff21924daebf1eb5ab2473a9ad3f7fb786f95` | `c0c7c30ac5c7900b21faf0ac956e390789b4cd7a` |

`from_v26`: 19 regions, 5921 bytes; payload 5576 bytes at 0x0803BF80-0x0803D547, SHA-1
`b346eece1d7c4a00ef74c0aad2fc37c689c04f80`. Apply / revert, `src/build_payload.py` and `tools/check_stack.py` pass on
both variants.

**Tested** on v27 `c0c7c30a...` in Unicorn: `unit_test_apapfp.py` 68 checks, all passed. `unit_test_sdrelief.py`
against the last v27 without the card record (`9baeb308...`): 141 of 154, every check of the card record itself
passing; the 13 that differ are one structural check written for another image layout and 12 "equal in the two
images" checks of the softPAP scenarios, which differ by construction since revision b. Not run: the emulator, any
device. Conformity of this algorithm is unchanged (blind: law 94.0 %, SensAwake 92.0 % with the device's marks,
82.9 % with its own detection; the 95 % criterion is not met).

> **State of this document.** This section is the newest and describes the files of the package as they are now;
> the sections below it were written for earlier builds. Where they give the SHA-1 of an output image, its
> checksums, byte counts, or the address or byte listing of a routine named here as changed or moved, the numbers
> of this section are the ones that hold. `src/build_payload.py` and `tools/check_stack.py` pass on every variant.


## Revision 2026-11-22 b

No change to the APAP F&P code or law. The `from_v26` variant is rebuilt because its input image changed (APAP
Lowenstein, second build of the day); the pass routines it chains to are read from the image (flattening step now
0x0803E09F).

| Variant | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| `.` | `60d7846b...` | `2bc97b16...` (unchanged) |
| `from_v26` (-> v27) | `3ddca136cf75351ba17a28946b7b05754ba6b231` | `7515a7dc42a54a8b5342e9ba028abc509397d71b` |

`from_v26` payload: 5576 bytes at 0x0803BF80-0x0803D547, SHA-1 `9a112e58dc5f082201b7a349bac6594762804432`; 19 regions.
Apply / revert, `src/build_payload.py` and `tools/check_stack.py` pass on both variants.

**Tested** on v27 `7515a7dc...` in Unicorn: `unit_test_apapfp.py` 68 checks, all passed. `unit_test_sdrelief.py`
against the last v27 without the card record (`9baeb308...`): 141 of 154; every check of the card record itself
passes (value written, lowered in almost every pass, equal to the lowest command of each breath, back to the therapy
pressure in an apnea). The 13 that differ are one structural check written for another image layout and 12
"therapy variables equal in the two images" checks of the softPAP scenarios, which now differ by construction: the
softPAP breathing phase and its state word changed in this build. Not run: the emulator, any device.

Conformity of this algorithm is unchanged from the section below (blind: law 94.0 %, SensAwake 92.0 % with the
device's marks, 82.9 % with its own detection; the 95 % criterion is not met).

> **State of this document.** This section is the newest; the sections below it were written for earlier builds.
> Where they give the SHA-1 of an output image, its checksums, byte counts, or the address or byte listing of a
> routine named here as changed or moved, the numbers of this section are the ones that hold. `patch.json`,
> `payload/`, `src/` and `tools/` of every variant are those of this revision, and `src/build_payload.py` and
> `tools/check_stack.py` pass on them.


## Revision 2026-11-22: pressure law of the second study, relief on the SD card

**Pressure response.** The law was rebuilt from US 7,882,834 (fig. 9) and checked case by case against the pressure
the SleepStyle recorded at the end of every 2-minute block (1530 blocks, 15 sessions): the size of an increase follows
the memory of the consecutive decreases (six of them count: +1.5; the count starts again at the seventh), a response
never takes the pressure past 10 from below, 10 s without another response after an increase, a hypopnea is answered
above 10 cmH2O too, a hypopnea within 30 s after a flow-limitation response is the same event, an event at the awake
pressure only brings the pressure back, events are ignored on the way back, and SensAwake leaves a descent or the
awake pressure on three flow-limited breaths in a row (no longer when the breathing settles). The awake detector is
the one of the previous build. New state word S7 (float slot 0xAE).
Agreement with the device, each session measured with the choices made on the others (blocks within 0.5 cmH2O): the
law with the SensAwake decision given 94.0 %; SensAwake triggered by the device's own marks 92.0 %; with this
payload's own awake detection 82.9 %. None of them reaches 95 %. What keeps the law from it are decisions of the
device's detectors that the recorded flow (expiratory relief 3 on every night) does not let one reproduce.

**SD card.** In the variant built on an image with the KairosPAP package, new routine `km_epr_step` (0x0803D1E4) on
the pointer at 0x080F886C (it held `lw_epr_record` of the APAP Lowenstein package, 0x0803BA81, which is called
first): while KPAP gives relief in Mode APAP or AutoSet for Her it lowers float variable 0x91, the expiratory
pressure the card records. In Mode APAP F&P itself the card already showed the pressure of this mode, the SensAwake
descents included; an awake detection writes no event on the card.

**Layout.** The area of the package now starts 512 bytes lower: 0x0803BE00-0x0803D5FF (strings at 0x0803BE00, Mode
option records at 0x0803BF00, code at 0x0803BF80). Code: 3768 bytes (base variant), 5576 bytes (variant `from_v26`).

**Numbers.** Output images: base + APAP F&P `2bc97b16c6b0dadf4fc4a1258fbb40a0caf9548a` (checksums 0d11 / cadf); v27
`7a1142b236fe84610dddadbf78aec1ef52228990` (e29c / 67a5). Regions: see `patch.json` of each variant.

**Proven.** `tools/unit_test_apapfp.py` on v27: 68 checks, all passed, payload equal to the reference model on every
pass (40 simulated minutes included). The card record: 153 behaviour checks on v27. Not run in the emulator in this
revision.

> **State of this document.** The sections below this one were written for the previous build. Where they give the
> SHA-1 of an output image, its checksums, the region count, or byte listings of a routine named here as changed or
> moved, the numbers of this revision are the ones that hold; `patch.json`, `payload/`, `src/` and `tools/` of every
> variant are those of this revision, and `src/build_payload.py` and `tools/check_stack.py` pass on them.


> **A reconstruction, not Fisher & Paykel firmware, and not clinically validated.** The pressure rules of
> this mode were measured on the recordings of one SleepStyle+ Auto (17 sessions, 58 hours, one user,
> one set of settings) and completed from patents and public training material. Nothing was taken
> from F&P firmware. The events that drive the rules are detected by the ResMed firmware of this
> machine, not by F&P's detectors, and the detector of awakening is this patch's own (section 4.3).
> **Nothing in this patch was run on a device or on a person**: it was run in an instruction
> emulator (Unicorn) against a reference model and in a machine emulator.

The patch adds a mode to the clinical **Settings** menu:

- One more entry, **APAP F&P**, on the page of the **Mode** setting, right after "APAP". Once chosen,
  the Mode row reads "APAP F&P".
- Inside the machine APAP F&P is **Mode AutoSet plus a stored flag**. Choosing it stores Mode =
  AutoSet and the flag; choosing any other mode clears the flag. The firmware never gets a Mode
  value it does not know, and everything that leaves the machine (data card, reports, modem)
  describes the night as Mode AutoSet, which is what the machine is running.
- The Settings list of the mode is the list of Mode AutoSet with one change: in the **Comfort** block
  the row **Response** gives place to a row **SensAwake** (On / Off, default On). Max Pressure, Min
  Pressure, Mask, Ramp Time, Start Pressure, EPR, EPR Type, EPR Level and the rest are the factory
  rows, with their factory function.
- **Pressure response.** The automatic pressure of the AutoSet is replaced by the rules of section 4:
  steps of 0.5 cmH₂O up on flow limitation, 1 cmH₂O up on hypopneas and on repeated apneas, 0.5 down
  after 150 s without events, between the Min Pressure and the Max Pressure settings.
- **SensAwake On.** When breathing looks awake the pressure goes slowly down to the **Start
  Pressure** setting (the pressure the ramp starts from) and stays there until the next respiratory
  event, which brings it back. A session with Ramp Time Off starts at the Start Pressure and goes up
  with the first event; with Ramp Time on, the factory ramp runs and SensAwake acts after it.
- Because the Start Pressure is the pressure SensAwake descends to, in APAP F&P that row is shown
  also while SensAwake is On (the factory shows it only while Ramp Time is not Off).
- SensAwake is edited like the factory EPR Level row: pressing the dial on the row starts the edit,
  turning it changes the value (back for Off, forward for On), pressing again stores it.
- The **Mode page is shown in a new order**: CPAP, AutoSet, **AutoSet for Her**, APAP, **APAP F&P**,
  S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC (and PCV last, where the Mode PCV package is present).
  Only the order on the page changes; the value stored for each mode is the factory one.
- Every other mode, Mode AutoSet included, is unchanged in menu and in therapy: each injected routine
  first calls what was there before and, when APAP F&P is not chosen, does nothing else.

On an input image that has the **KairosPAP** and **APAP Lowenstein** packages (the `from_v26`
variant) two more things are done, both asked for by the owner of these images:

- The Mode option "APAP" (the mode the APAP Lowenstein package changes) is named **APAP Löw**, on
  the Mode page and on the Mode row. The texts of the factory and of that package are not touched;
  the earlier images are not rebuilt.
- The **KPAP** comfort layer of the KairosPAP package, which acts in Mode CPAP and Mode AutoSet,
  also acts in **Mode APAP (Löw)** and in **Mode AutoSet for Her**, and its row is shown there
  (section 6.6). In APAP F&P it acts as in AutoSet, without any change: APAP F&P is Mode AutoSet.

**Where things come from.** Read this before relying on the therapy:

| Part | Source |
|---|---|
| Size and timing of the pressure steps, what an isolated apnea does, the descent and the return of SensAwake, where a session starts | Measured on the card of a SleepStyle+ Auto (section 4.5) |
| Trigger of the flow-limitation step (three limited breaths), no response from 10 cmH₂O up for apneas and hypopneas, the window between apneas and the pause after three responses, no response to snoring, the faster descents after more detections | Patents and training material of the manufacturer, as collected in the owner's dossier; not seen on the card |
| Detection of flow limitation, apneas and hypopneas | The factory AutoSet detectors of this machine (ResMed) |
| Detection of awakening | This patch: a rule on the volume and the period of the last five breaths, calibrated on the card against the device's own SensAwake marks. It agrees with those marks in 37 % of the episodes (section 4.3) |
| Delivery of the pressure (how fast it moves, the ramp, EPR, the limits) | The factory code, unchanged |
| APAP F&P as an entry of the Mode page that is stored as Mode AutoSet plus a flag; the order of the page | This patch's own design, after the Mode PCV package |
| The KPAP comfort layer | The KairosPAP package of this folder, source text unchanged |

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

## 1. Variants and files

There are two variants of the same patch, for two input images (ASV line only):

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | base → base + this patch (`MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-APAPFP.bin`) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` → `3008b8f4dd7c853a3e3413208371d7467e368773` |
| `from_v26/` | v26 → **v27** (the name of v26 with v26 → v27) | `c1cf98dacaf0cb75853a4736da771d2ffbacdc32` → `9baeb30874b9b67d806dba351792f78234f6a83d` |

| | `.` | `from_v26/` |
|---|---|---|
| Regions / bytes written | 16 / 3771 | 18 / 5465 |
| Bytes that differ between input and output (checksums included) | 3651 | 5345 |
| Injected code | 3456 bytes, `0x0803C180`–`0x0803CEFF` | 5124 bytes, `0x0803C180`–`0x0803D583` |
| Mode options | 12 → 13, APAP F&P is option 12 | 13 → 14, APAP F&P is option 13 (PCV is 12) |
| "APAP Löw", KPAP in two more modes | no (the input has neither package) | yes |

```
apply_patch.py          applies or reverts patch.json on a copy of the image (checks the SHA-1 of the input)
patch.json              the regions: address, length, bytes before, bytes after
payload/                apapfp_code.bin (the injected code), apapfp.lst (listing), apapfp.sym (symbols)
src/                    apapfp.c, kpap_modes.c, kpap_step.inc, variants.json, build_payload.py
tools/                  fp_model.py (reference model), unit_test_apapfp.py, check_stack.py, check_readme.py,
                        make_patch.py, annotations.json
screens/                frames of the machine emulator
from_v26/               the same for the v26 input: apply_patch.py, patch.json, payload/, tools/annotations.json
```

To apply (the input is not modified; the output is a new file):

```
python apply_patch.py <input image> <output image>
python apply_patch.py --revert <patched image> <output image>
```

To rebuild the payload from source and compare it with the stored one: `python src/build_payload.py`
(needs arm-none-eabi-gcc; section 9). To run the tests: section 8.

## 2. The menu, as seen

Mode page (v27), from the top: CPAP, AutoSet, AutoSet for Her, APAP Löw, APAP F&P, S, ST, T, VAuto,
ASV, ASVAuto, iVAPS, PAC, PCV.

Settings list in Mode APAP F&P (v27, defaults): Therapy (heading), Mode (APAP F&P), Max Pressure,
Min Pressure, KPAP, Mask, Comfort (heading), **SensAwake**, Ramp Time, Start Pressure, EPR, and the
rest of the list exactly as in Mode AutoSet. In the base variant the list is the same without KPAP.

| Row | In Mode AutoSet | In Mode APAP F&P |
|---|---|---|
| Response | shown | hidden |
| SensAwake | not there | shown |
| Start Pressure | shown while Ramp Time is not Off | shown while Ramp Time is not Off **or SensAwake is On** |
| every other row | as the factory decides | the same |

## 3. What is stored

| Setting | Variable | Values |
|---|---|---|
| Mode | `0x020D` (MOP), factory | 1 (AutoSet) while APAP F&P is chosen |
| APAP F&P flag | `0x0098` (RCF), a numeric variable airbreak-plus had reclaimed and left unused | 0, 1 |
| SensAwake | `0x0099` (RCM), the same kind | 0 Off, 1 On (default 1) |

Both new variables are stored by the firmware like any other setting. Min Pressure, Max Pressure,
Start Pressure, Ramp Time, EPR and the others are the variables of Mode AutoSet: **APAP F&P and
AutoSet share their values.**

If the Mode is changed by something other than the Mode page while the flag is set, the flag is
cleared the next time the Settings list is refreshed (`fp_sa_update_visible`), and it has no effect
meanwhile: every routine tests "flag = 1 **and** Mode = AutoSet".

## 4. The pressure rules

The reference is `tools/fp_model.py`. The payload does the same arithmetic, and the unit test
compares the two on every pass (section 8.1). One pass of the rules is 100 ms, the cadence of the
factory AutoSet modules. Pressures in cmH₂O.

### 4.1 Level of the APAP

The level above Min Pressure is a whole number of steps of 0.5, from 0 up to what Max Pressure
allows.

| Rule | What happens | Source |
|---|---|---|
| R1 | 150 s without any event: one step down (0.5), until the minimum | card: 109 plateaus (60 of exactly 150 s at a resolution of 10 s); dossier: 2.5 min |
| R2 | The current breath and the two before it flow limited: one step up (0.5). While the run of limited breaths goes on, one more step every 2 more limited breaths. A breath that is not limited ends the run | trigger: dossier (patent); size: card, +0.5 at every pressure from 7.0 to 11.5 (20 of 27 isolated cases); pace of the further steps: chosen to fit the 0.08 cmH₂O/s seen on the card during long flow limitation, **not settled by the measurements** |
| R3 | Hypopnea: two steps up (1.0), only while the pressure is below 10 | card: +1.0 in 4 of 5 cases between 7 and 8.5, none at 12.0; limit of 10: dossier |
| R4 | Obstructive apnea: the first one only starts a window of 150 s; another one inside the window: two steps up (1.0), only below 10, and the window starts again. After three such responses, apneas are not answered for 5 minutes | card: isolated apnea no response (2 of 2), two apneas +1.0 (1 case); window, limit and pause: dossier, **not seen on the card** |
| R5 | Snoring: no response. Central apneas: no response | dossier |
| R6 | The level never passes Max Pressure − Min Pressure | — |
| R9 | During the settling time of the factory at the start of therapy (section 6.4) events are not answered | — |

A flow-limited breath is a breath during which the factory flattening module raised its pressure
component; hypopneas and obstructive apneas are the counts the firmware keeps (variables `0x0117`
and `0x0121`). The size of the factory's own responses is discarded (section 6.4).

### 4.2 SensAwake

| Rule | What happens | Source |
|---|---|---|
| R7 | Awakening recognised (4.3) while SensAwake is On: the pressure goes down at 0.025 cmH₂O/s towards the **awake pressure** = the Start Pressure setting (never below 4.0, never above Min Pressure). A second to fifth detection during the descent make it 0.05 cmH₂O/s, a sixth to ninth 0.1, more 0.2 | card: median 0.023 cmH₂O/s (7 to 4 in about 2.5 min), some at 0.048, 0.07–0.10, 0.13–0.17; the steps of the rate: dossier |
| R7 | At the awake pressure the level of the APAP is back at the minimum, and the pressure stays until an event that gets a response (R2, R3, R4). That event brings the pressure to minimum + its step, at 0.12 cmH₂O/s | card: stays of 20 s to 83 min; median of 48 returns 0.12 cmH₂O/s |
| R7b | During a descent, 20 breaths in a row without the awake condition: the descent is given up and the pressure returns at 0.12 cmH₂O/s | card: 11 of 36 descents stop midway, about 80 s after the mark, and only 2 of those have an event mark; the number 20 was fitted so that the model spends as long below 6.5 as the device did |
| R8 | First pass of a therapy with SensAwake On, Ramp Time Off and a Start Pressure below Min Pressure: the session starts at the awake pressure, as if a descent had just ended. With Ramp Time on the factory ramp runs and the rules start from the minimum | card: sessions with SensAwake at 4.0 and no ramp start at 4.0 and stay until the first event (6 to 30 min); the ramp case was confirmed by the owner as the behaviour of the original, the card has no such session |
| — | SensAwake switched Off while the pressure is down: it returns at 0.12 cmH₂O/s | — |

With the Start Pressure equal to Min Pressure SensAwake has nothing to lower: on a detection the
level of the APAP goes back to the minimum, at the same rate.

The relief of the SleepStyle (a fixed drop of 3 cmH₂O in expiration at its level 3, none at the
awake pressure) is **not** part of this mode: the list is the list of the AutoSet, which has EPR,
and EPR works as in the AutoSet.

### 4.3 The detector of awakening

Breaths are found on the patient flow (float variable `0x25`, sampled every 100 ms): inspiration
starts when the flow passes +2 L/min, expiration when it passes −2 L/min, each phase lasting at
least 0.5 s. An inspiration counts as a breath when its volume is at least 25 % of a **baseline**,
a running mean of the breath volumes (1/40 per breath, starting at 300 ml). The last five breaths
are kept: volume (in units of 16 ml) and time since the breath before.

**Awake condition**, tested as each breath ends: the mean volume of the five breaths is above 1.40
times the baseline **and** the longest minus the shortest of their five periods is above 0.50 times
the mean period. A detection is two breaths in a row that meet it.

This is not the detector of the SleepStyle (described in the dossier as a neural network over
windows of five breaths). On the card, aligned on the device's own marks, breathing shows no sharp
signature at the instant of a mark; simple measures of irregularity do not separate the marked
stretches from the rest of the night. The rule above was chosen on the **specific** side: a false
detection lowers the pressure until the next event, a missed one only gives no comfort.

| Measured on the card (49 278 windows of five breaths, 73 marked episodes in the 14 sessions with SensAwake on) | |
|---|---|
| Marked episodes with a detection between 90 s before the mark and its end | 27 of 73 (37 %) |
| Detections more than 2 min away from any mark | 1.9 per hour |
| Detections in the 3 sessions with SensAwake off | 2.9 per hour |
| The device's own marks | 1.3 per hour |
| Neighbouring rules: 1.35 / 0.55 / 1 breath; 1.50 / 0.60 / 1 breath; 1.40 / 0.80 / 2 breaths | 38 of 73 at 3.0 per hour; 26 of 73 at 1.7; 20 of 73 at 1.5 |

A property of the rule: the baseline follows the breathing, so steadily larger breathing meets the
condition for about 20 breaths and then no longer. A long descent (3 cmH₂O takes 120 s) can
therefore be given up by R7b before it ends. On the card the device completed 25 of 36 descents.

### 4.4 Model against the card

The model was run over the 16 sessions that have a flow recording (52.2 h), fed with the flow of
the card and with the device's own event marks (a mark of flow limitation = three limited breaths,
a hypopnea mark = one hypopnea, an apnea mark = one obstructive apnea), and its pressure compared
with the pressure the device used, in windows of 10 s.

| | Descent started at the device's SensAwake marks | Descent started by the model's own detector |
|---|---|---|
| Mean absolute difference | 0.57 cmH₂O | 0.85 cmH₂O |
| Windows within 0.5 / within 1.0 | 74 % / 80 % | 64 % / 70 % |
| Mean pressure (device 6.71) | 6.73 | 6.80 |
| Time below 6.5 (device 19.8 %) | 16.2 % | 14.7 % |

In the sessions without descents (awake pressure equal to the minimum, or SensAwake off) the mean
difference is 0.01 to 0.31, one session 0.69. **Limits of this comparison:** the device's pressure
is estimated from a mask-pressure recording at 1 Hz; the device's ramp was not simulated (sessions
with a ramp are compared from minute 25 on); the events are the device's marks of 20 s, not what
the ResMed detectors would have seen on the same nights; one user, one set of settings (7 to 13
cmH₂O).

### 4.5 The recordings

A data card of a SleepStyle+ Auto (firmware reported as "SleepStyle V1.3"), read with the formats
documented by the OSCAR project: 17 sessions, 58.4 h, APAP 7.0 to 13.0, expiratory relief level 3,
SensAwake on at 4.0 (7 sessions), on at 7.0 (7 sessions) and off (3 sessions), ramp on in 5
sessions. The recordings stay with the owner; they are not part of this package.

## 5. How the Mode page works, and what is changed

The Mode row of the Settings list is created by a call at `0x08062058` to the factory routine that
builds the row of an option variable (`0x08065D54`). For a variable with many options that row owns
a **page** (the screen with one row per option) and the page owns an **option set**: an object whose
method table (`0x080F567C`) is the only way the page reads and writes the variable. The byte at
offset `0x15` of the accessor inside the set (the set + 4) is the option being shown.

| Entry of the option set | Factory | What it does |
|---|---|---|
| 0, 1 | `0x0806586E`, `0x08065874` | next / previous allowed option |
| 2 | `0x0806587A` | load: option shown ← stored value |
| 3 | `0x08065880` | store: stored value ← option shown |
| 7 | `0x0806589E` | text of the option shown |
| 9 | `0x080658AC` | the option shown |

The page (constructor `0x0806E93C`) creates one row object per allowed option number, 0 to the
number of options − 1 of the descriptor, and keeps them in an array at offset `0x18` of the page,
**in the order of the option numbers**. Each row (class table `0x080F4354`) holds the set at offset
`0x0C` and its option number at offset `0x10`; its entry 4 (`0x0806ECD2`) draws it and fetches the
text as "first option string of the descriptor + option number".

### 5.1 One more option that is never stored

The descriptor of the Mode variable gets one more option (count N → N + 1) and a new list of N + 1
string records (section 7.2). The new option, number N, is what the page shows for the stored pair
"Mode = AutoSet, flag = 1":

- **load** (`fp_set_load`): after the previous load routine, if the option is AutoSet and the flag
  is set, the option becomes N. (If N itself were ever found stored, it is put right: Mode =
  AutoSet, flag = 1.)
- **store** (`fp_set_commit`): if the option is N, the previous store routine is given AutoSet and
  the flag is set afterwards; for any other option the previous routine runs and the flag is
  cleared.
- the **text of the Mode row** (`fp_mode_text`, entry 25 of the row's table): the factory writes the
  name of the stored mode (AutoSet); while APAP F&P is on, the text of option N is written over it.

"Previous" is what the input image had: the factory routines in the base image, the routines of the
Mode PCV package in v26 (which do the same for PCV = Mode PAC + its own flag). The build finds the
tables of the previous package in the input image; `fp_hook_mode` swaps the tables only if the row
it gets has exactly those.

### 5.2 The order of the page

With the tables above the page works in **positions**: `fp_order[position] = option`.

| | position → option |
|---|---|
| `.` | `0 1 11 2 12 3 4 5 6 7 8 9 10` |
| `from_v26/` | `0 1 11 2 13 3 4 5 6 7 8 9 10 12` |

(0 CPAP, 1 AutoSet, 2 APAP, 3 S, 4 ST, 5 T, 6 VAuto, 7 ASV, 8 ASVAuto, 9 iVAPS, 10 PAC, 11 AutoSet
for Her, 12 PCV in v26, last = APAP F&P.)

- load ends by turning the option into its position; store begins by turning the position back.
  The dial steps, the mark of the current option and the rows of the page then all go by position
  without any change of theirs.
- The two routines that fetch a text by the number are given the option for the time of the call
  and the position is put back: entry 7 of the set (`fp_set_text`) and entry 4 of each row of the
  page (`fp_opt_draw`; the rows get a copy of their class table with that entry replaced).

The string records stay in the order of the stored values, so the text of the Mode row and anything
else in the firmware that names a mode by its value is as before.

## 6. The therapy, and what is changed

### 6.1 The factory AutoSet: modules, components, sum

The therapy keeps its working values in two arrays: integer variables at `0x2000E750 + 4 × n` and
float variables at `0x2000E948 + 4 × n`. A module is an object with a method table whose seventh
entry (offset `0x18`) is its **step**. In the AutoSet running mode (integer `0x6F` = 2; Mode
AutoSet, APAP and AutoSet for Her), measured in the machine emulator: the four modules below step
every 100 ms, the ramp module every 20 ms, the EPR module and the final command every 10 ms.

| Module | Step entry | Factory step | Keeps |
|---|---|---|---|
| Flow limitation (flattening) | `0x080F8B18` | `0x080B7230` | float `0xA2`, its pressure component |
| Snore | `0x080F92B0` | `0x080B2F88` | float `0xD5` |
| Apnea | `0x080F8D58` | `0x080B96F4` | float `0x2B` |
| Sum | `0x080F88B4` | `0x080B9C54` | float `0x28`, the automatic pressure |

The sum routine reads the **floor** of the automatic pressure (float `0xC9` = Min Pressure plus an
amount another module keeps, 0 at the start), adds the three components and keeps the result
between the floor and Max Pressure (`0x080BA092`). The ramp module (`0x080BB734`) then moves the
therapy pressure (float `0x2D`) towards that target: measured in Unicorn with the factory code, at
most 0.02 cmH₂O per pass of 20 ms (1 cmH₂O/s), downwards at once, upwards only while the patient is
inspiring, and with no comparison against Min Pressure after the sum.

### 6.2 The four entry points

- `fp_flat_step`: calls the previous step. In APAP F&P it then runs one pass of the rules
  (`fp_engine`, compiled into it), told whether the factory routine has just raised its component (a
  flow-limited breath), and writes the level of the APAP into float `0xA2`.
- `fp_snore_step`, `fp_apnea_step`: call the previous step; in APAP F&P the component is then set
  to 0, so the factory sum adds only the level above.
- `fp_sum_step`: in APAP F&P, while SensAwake holds the pressure down, the floor (float `0xC9`) is
  lowered by the descent **for the time of the factory sum routine** and put back afterwards (never
  below 4 cmH₂O). The sum and its limiter then work with the lowered floor, and the ramp module
  delivers the descent and the return like any other change of the target. The module that keeps
  the floor is not touched, and nothing depends on the order in which the modules run.

"Previous" is the factory step in the base image; in v26 it is the entry point of the APAP
Lowenstein package for the first three (that package acts only in Mode APAP and otherwise calls the
factory) and the factory routine for the sum.

### 6.3 State

Eight words. Six are float slots used as 32-bit words (`0xAF`, `0xB0`, `0xB1`, `0xB3`, `0xB4`,
`0xB5`) and two are integer slots (`0x64`, `0x66`); all belong to the iVAPS modules (ventilation
estimator, servo, rate). Measured in the machine emulator: in the AutoSet running mode those
modules' step routines are never called (their set-up routines run once), and the words are 0.

| Word | Content |
|---|---|
| float slot `0xAF` | last pass seen (12 bits), clock of R1 (11), run of limited breaths (3), limited breath in course (1), SensAwake state (2: asleep, descending, at the awake pressure, returning), breaths in a row in the awake condition (2) |
| float slot `0xB0` | window between apneas (11), pause (12), responses in the group (2), detections of the descent (4) |
| float slot `0xB1` | mark `0xA` (4), breath phase (2), passes in the phase (6), passes since the last breath (8), breaths in the window (3), level in steps (6) |
| float slot `0xB3` | last apnea count and last hypopnea count (4 + 4), breaths without the awake condition (6), SensAwake descent in units of 1/16384 cmH₂O (18) |
| float slots `0xB4`, `0xB5`, integer `0x64` | the five breaths of the window (volume 8 bits, period 8 bits each) and the baseline volume (16 bits, 1/16 ml) |
| integer `0x66` | the inspired volume of the breath in course, a float |

The state starts again when the mark is missing or when more than 0.5 s passed since the last pass
(therapy was stopped). The Mode PCV package uses integers `0x64` and `0x66` too, but only in Mode
PAC; the KairosPAP package uses integer `0x08`, `0x41` and float slot `0x21`, which this mode does
not touch.

### 6.4 The settling time

At the start of therapy the factory holds the automatic pressure at the floor and sets the three
components to 0 while integer `0x76` is not 0. That flag belongs to the ramp timer (module
`0x080A2454`, step `0x080A2544`): it is set when therapy starts and cleared when the Ramp Time has
run out and at least 60 s have passed. During it the rules of 4.1 wait; the SensAwake descent
applies, so a session with Ramp Time Off can start at the awake pressure.

### 6.5 KPAP and EPR in APAP F&P

Both act on the pressure after the automatic target and are not changed: EPR through the relief
term (float `0x29`), KPAP (where present) on the final command. KPAP gives no relief at 5 cmH₂O and
below, so there is none at an awake pressure of 4.

### 6.6 KPAP in Mode APAP and Mode AutoSet for Her (`from_v26` only)

The KairosPAP package puts its routine `kp_pressure_final` at the step entry of the module that
forms the final pressure command (`0x080F93D0`): it runs the factory routine (`0x080BC992`) and then
takes its relief from the command when the machine is in the CPAP or AutoSet running mode, KPAP is
On and the Mode setting is CPAP or AutoSet.

This patch puts `km_pressure_final` (`src/kpap_modes.c`) at that entry. It calls `kp_pressure_final`
first, unchanged, and then, in the AutoSet running mode with KPAP On and the Mode setting **APAP
(2)** or **AutoSet for Her (11)**, applies the same layer: `kp_step()`, the source text of the
KairosPAP package (`src/kpap_step.inc`, copied by the build, not edited), compiled with that
package's compiler options. Its three state words are others (integers `0x65`, `0x67`, `0x68`, of
the iVAPS rate module): in Mode APAP the three words of KairosPAP hold the state of the APAP
Lowenstein package.

The row KPAP is shown in the two modes by changing the mode mask of its record in the airbreak
menu registry from `0x00000003` to `0x00000807`. No new row is created.

In Mode APAP (Löw) with softPAP and KPAP both On, both act: KPAP takes its relief from the final
command, after the relief term softPAP writes, never below 5 cmH₂O. This is what KPAP and EPR do
together in Mode AutoSet. The two together were not tested with breathing.

## 7. The regions

### 7.1 Table (variant `.`)

Bytes before and after, as `tools/check_readme.py` checks them against the two images.

| Address | Bytes | Region | Before | After |
|---|---|---|---|---|
| `0x08005C4C` | 28 | `var_rcf_descriptor` | `870000000801de00060000001800000001000000000001000100de00` | `070000000801de00000000000100000000000000000001000100de00` |
| `0x08005C68` | 28 | `var_rcm_descriptor` | `870000000801de00060000001800000001000000000001000100de00` | `070000000801b46f010000000100000000000000000001000100de00` |
| `0x0800858D` | 1 | `mode_option_count` | `0c` | `0d` |
| `0x08008594` | 2 | `mode_option_strings` | `f100` | `d46f` |
| `0x0803C000` | 115 | `new_strings` | `ff` × 115 | `section 7 / patch.json` |
| `0x0803C100` | 104 | `mode_option_records` | `ff` × 104 | `section 7 / patch.json` |
| `0x0803C180` | 3456 | `payload_code` | `ff` × 3456 | `payload/apapfp_code.bin` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `50` |
| `0x08062058` | 4 | `hook_mode` | `03f07cfe` | `daf7b4f9` |
| `0x08062442` | 4 | `hook_response` | `02f023fd` | `d9f7e9ff` |
| `0x080624C4` | 4 | `hook_start` | `02f0e2fc` | `d9f7ccff` |
| `0x080637C6` | 8 | `menu_registry_record` | `ffffffffffffffff` | `7f01990002000000` |
| `0x080F88B4` | 4 | `step_sum` | `559c0b08` | `bdcb0308` |
| `0x080F8B18` | 4 | `step_flat` | `31720b08` | `7dc40308` |
| `0x080F8D58` | 4 | `step_apnea` | `f5960b08` | `a1cb0308` |
| `0x080F92B0` | 4 | `step_snore` | `892f0b08` | `89cb0308` |

### 7.2 Variables, strings and the Mode descriptor

The two reclaimed variables (descriptor: flags, group, name string, default, maximum, minimum, …,
step, unit string). Before:

```
08005C4C  87 00 00 00 08 01 de 00 06 00 00 00 18 00 00 00 01 00 00 00 00 00 01 00 01 00 de 00
08005C68  87 00 00 00 08 01 de 00 06 00 00 00 18 00 00 00 01 00 00 00 00 00 01 00 01 00 de 00
```

After: RCF, the flag (no name: string `0x00DE`; 0 to 1) and RCM, SensAwake (name = the new string
28596; default 1, 0 to 1):

```
08005C4C  07 00 00 00 08 01 de 00 00 00 00 00 01 00 00 00 00 00 00 00 00 00 01 00 01 00 de 00
08005C68  07 00 00 00 08 01 b4 6f 01 00 00 00 01 00 00 00 00 00 00 00 00 00 01 00 01 00 de 00
```

The descriptor of Mode: the byte at `0x0800858D` is the number of options, the word at `0x08008594`
the string of the first option. Before and after:

```
08008584  07 00 0b 00 73 01 0c 00 07 0c 00 00 ff ff 00 00 f1 00 00 00
08008584  07 00 0b 00 73 01 0c 00 07 0d 00 00 ff ff 00 00 d4 6f 00 00
```

A string id is `(address of its record − 0x08004260) / 8`; a record is the longest length and a
pointer to an array of one index per language into the table of text pointers at `0x0801FAD0`
(index = `(address − 0x0801FAD0) / 4`). New records in erased flash of the configuration block:

```
0803C000  09 00 00 00 10 c0 03 08 ff ff ff ff ff ff ff ff
0803C010  60 71 60 71 60 71 60 71 60 71 60 71 60 71 00 00
0803C020  61 71 61 71 61 71 61 71 61 71 61 71 61 71 00 00
0803C050  60 c0 03 08 6a c0 03 08
0803C060  53 65 6e 73 41 77 61 6b 65 00 41 50 41 50 20 46
0803C070  26 50 00
```

`0x0803C000` is record 28596, "SensAwake"; `0x0803C010` and `0x0803C020` are the index arrays of
"SensAwake" and "APAP F&P" (the same index in every language: the two names are not translated);
`0x0803C050` the two text pointers; `0x0803C060` the texts. The font of the menus has the glyph of
"&" (and of "ö"); the build checks it.

The options of Mode, records 28628 to 28640 at `0x0803C100`: copies of the twelve records in use,
which point at the factory index arrays and so follow the language, and the new one:

```
0803C100  04 00 00 00 b0 4e 01 08
0803C108  07 00 00 00 c0 4e 01 08
0803C110  04 00 00 00 d0 4e 01 08
0803C118  01 00 00 00 e0 4e 01 08
0803C120  02 00 00 00 f0 4e 01 08
0803C128  01 00 00 00 00 4f 01 08
0803C130  05 00 00 00 10 4f 01 08
0803C138  03 00 00 00 20 4f 01 08
0803C140  07 00 00 00 30 4f 01 08
0803C148  05 00 00 00 40 4f 01 08
0803C150  04 00 00 00 50 4f 01 08
0803C158  0f 00 00 00 60 4f 01 08
0803C160  08 00 00 00 20 c0 03 08
```

### 7.3 The three hooks in the list builder

The Mode row. Before and after:

```
08062052  00 21        movs    r1, #0
08062054  40 f2 0d 20  movw    r0, #0x20d
08062058  03 f0 7c fe  bl      #0x8065d54            creates the row of the option variable in r0
0806205C  01 00        movs    r1, r0
0806205E  20 00        movs    r0, r4
08062060  02 f0 14 ff  bl      #0x8064e8c            appends it to the list
```

```
08062052  00 21        movs    r1, #0
08062054  40 f2 0d 20  movw    r0, #0x20d
08062058  da f7 b4 f9  bl      #0x803c3c4            bl fp_hook_mode
0806205C  01 00        movs    r1, r0
0806205E  20 00        movs    r0, r4
08062060  02 f0 14 ff  bl      #0x8064e8c
```

The Response row (variable `0x0221`), the first row of the Comfort block; this is its only site in
the image. Before and after:

```
08062434  00 21        movs    r1, #0
08062436  40 f2 21 20  movw    r0, #0x221            Response
0806243A  03 f0 8b fc  bl      #0x8065d54            creates the row
0806243E  01 00        movs    r1, r0
08062440  20 00        movs    r0, r4
08062442  02 f0 23 fd  bl      #0x8064e8c            appends it
```

```
0806243E  01 00        movs    r1, r0
08062440  20 00        movs    r0, r4
08062442  d9 f7 e9 ff  bl      #0x803c418            bl fp_hook_response
```

The Start Pressure row of the AutoSet (variable `0x01D4`). Before and after:

```
080624A8  1c 20        movs    r0, #0x1c
080624AA  01 f0 57 fc  bl      #0x8063d5c
080624AE  00 28        cmp     r0, #0
080624B0  05 d0        beq     #0x80624be
080624B2  00 22        movs    r2, #0
080624B4  4f f4 ea 71  mov.w   r1, #0x1d4            Start Pressure of the AutoSet
080624B8  03 f0 d0 ff  bl      #0x806645c            constructor of a row edited in place
080624BC  00 e0        b       #0x80624c0
080624BE  00 20        movs    r0, #0
080624C0  01 00        movs    r1, r0
080624C2  20 00        movs    r0, r4
080624C4  02 f0 e2 fc  bl      #0x8064e8c            appends it
```

```
080624C0  01 00        movs    r1, r0
080624C2  20 00        movs    r0, r4
080624C4  d9 f7 cc ff  bl      #0x803c460            bl fp_hook_start
```

The capacity of the list (one more row object). Before and after:

```
08061FB8  01 23        movs    r3, #1
08061FBA  4f 22        movs    r2, #0x4f             capacity
08061FBC  31 00        movs    r1, r6
08061FBE  03 f0 cb f9  bl      #0x8065358
08061FB8  01 23        movs    r3, #1
08061FBA  50 22        movs    r2, #0x50
08061FBC  31 00        movs    r1, r6
08061FBE  03 f0 cb f9  bl      #0x8065358
```

The record of the SensAwake row in the airbreak menu registry (container `0x7F`, numeric variable,
id `0x0099`, mode mask = AutoSet), written over the terminator:

```
080637C6  7f 01 99 00 02 00 00 00
```

### 7.4 The four step pointers

Before and after (each line is one pointer):

```
080F8B18  31 72 0b 08
080F92B0  89 2f 0b 08
080F8D58  f5 96 0b 08
080F88B4  55 9c 0b 08
```

```
080F8B18  7d c4 03 08
080F92B0  89 cb 03 08
080F8D58  a1 cb 03 08
080F88B4  bd cb 03 08
```

### 7.5 The injected code

`payload/apapfp_code.bin`, 3456 bytes at `0x0803C180`–`0x0803CEFF` (SHA-1 `3c34b6248270b6921e180873e9dd1878aa63a304`),
compiled from `src/apapfp.c`. Symbols (variant `.`):

| Symbol | Address | What |
|---|---|---|
| `state_live` | `0x0803C180` | the state words hold a state of the last 0.5 s |
| `fp_set_text` | `0x0803C1AC` | entry 7 of the option set |
| `fp_on` | `0x0803C1CC` | flag = 1 and Mode = AutoSet |
| `fp_set_load` | `0x0803C1EC` | entry 2 of the option set |
| `fp_mode_text` | `0x0803C270` | entry 25 of the Mode row |
| `fp_resp_update_visible` | `0x0803C292` | entry 12 of the Response row |
| `fp_sa_update_visible` | `0x0803C2BA` | entry 12 of the SensAwake row |
| `fp_start_update_visible` | `0x0803C300` | entry 12 of the Start Pressure row |
| `fp_sa_text` | `0x0803C332` | entry 25 of the SensAwake row: On / Off |
| `fp_opt_draw` | `0x0803C35A` | entry 4 of the rows of the Mode page |
| `fp_set_commit` | `0x0803C37C` | entry 3 of the option set |
| `fp_hook_mode` | `0x0803C3C4` | hook at `0x08062058` |
| `fp_hook_response` | `0x0803C418` | hook at `0x08062442` |
| `fp_hook_start` | `0x0803C460` | hook at `0x080624C4` |
| `fp_flat_step` | `0x0803C47C` | step of the flattening module, with the rules |
| `fp_snore_step` | `0x0803CB88` | step of the snore module |
| `fp_apnea_step` | `0x0803CBA0` | step of the apnea module |
| `fp_sum_step` | `0x0803CBBC` | step of the sum module |
| `fp_set_vtable` | `0x0803CC44` | table of the option set (factory `0x080F5674`, entries 2, 3, 7 replaced) |
| `fp_mode_vtable` | `0x0803CC84` | table of the Mode row (factory `0x080F370C`, entry 25) |
| `fp_opt_vtable` | `0x0803CD08` | table of the rows of the Mode page (factory `0x080F434C`, entry 4) |
| `fp_resp_vtable` | `0x0803CD74` | table of the Response row (factory `0x080F370C`, entry 12) |
| `fp_sa_vtable` | `0x0803CDF8` | table of the SensAwake row (factory `0x080F2BB0`, entries 12, 25) |
| `fp_start_vtable` | `0x0803CE7C` | table of the Start Pressure row (factory `0x080F2BB0`, entry 12) |

Each table is a copy of the factory table (two header words, then the entries); the build compares
every other word with the image. The routines of the menu, from the listing (bytes in memory order):

```
0803C1CC  08 b5        push {r3, lr}
0803C1CE  98 20        movs r0, #152   ; 0x98
0803C1D0  2a f0 f9 fe  bl 8066fc6                        the flag
0803C1D4  01 28        cmp r0, #1
0803C1D6  07 d1        bne.n 803c1e8
0803C1D8  40 f2 0d 20  movw r0, #525   ; 0x20d           Mode
0803C1DC  2a f0 f3 fe  bl 8066fc6
0803C1E0  43 1e        subs r3, r0, #1
0803C1E2  58 42        negs r0, r3
0803C1E4  58 41        adcs r0, r3
0803C1E6  08 bd        pop {r3, pc}
0803C1E8  00 20        movs r0, #0
0803C1EA  fc e7        b.n 803c1e6
```

```
0803C1EC  10 b5        push {r4, lr}
0803C1EE  04 46        mov r4, r0
0803C1F0  29 f0 43 fb  bl 806587a                        the previous load routine
0803C1F4  63 7e        ldrb r3, [r4, #25]                the option shown
0803C1F6  0c 2b        cmp r3, #12                       the new option, found stored: put right (Mode = AutoSet, flag = 1)
0803C1F8  15 d1        bne.n 803c226
0803C1FA  01 21        movs r1, #1
0803C1FC  40 f2 0d 20  movw r0, #525   ; 0x20d
0803C200  2a f0 3d fe  bl 8066e7e
0803C204  01 21        movs r1, #1
0803C206  98 20        movs r0, #152   ; 0x98
0803C208  2a f0 39 fe  bl 8066e7e
0803C20C  62 7e        ldrb r2, [r4, #25]                option -> position (fp_order)
0803C20E  0b 49        ldr r1, [pc, #44] @ (803c23c)
0803C210  00 23        movs r3, #0
0803C212  11 f8 01 0b  ldrb.w r0, [r1], #1
0803C216  82 42        cmp r2, r0
0803C218  03 d0        beq.n 803c222
0803C21A  01 33        adds r3, #1
0803C21C  0d 2b        cmp r3, #13
0803C21E  f8 d1        bne.n 803c212
0803C220  13 46        mov r3, r2
0803C222  63 76        strb r3, [r4, #25]
0803C224  10 bd        pop {r4, pc}
0803C226  01 2b        cmp r3, #1                        AutoSet with the flag set: the new option
0803C228  f0 d1        bne.n 803c20c
0803C22A  98 20        movs r0, #152   ; 0x98
0803C22C  2a f0 cb fe  bl 8066fc6
0803C230  01 28        cmp r0, #1
0803C232  04 bf        itt eq
0803C234  0c 23        moveq r3, #12
0803C236  63 76        strbeq r3, [r4, #25]
0803C238  e8 e7        b.n 803c20c
0803C23A  00 bf        nop
0803C23C  34 cc 03 08  .word 0x0803cc34
```

```
0803C37C  f8 b5        push {r3, r4, r5, r6, r7, lr}
0803C37E  46 7e        ldrb r6, [r0, #25]
0803C380  0c 2e        cmp r6, #12
0803C382  04 46        mov r4, r0
0803C384  33 46        mov r3, r6
0803C386  0f d8        bhi.n 803c3a8
0803C388  0d 4b        ldr r3, [pc, #52] @ (803c3c0)
0803C38A  9b 5d        ldrb r3, [r3, r6]
0803C38C  0c 2b        cmp r3, #12
0803C38E  0b d1        bne.n 803c3a8
0803C390  01 27        movs r7, #1
0803C392  47 76        strb r7, [r0, #25]
0803C394  29 f0 74 fa  bl 8065880
0803C398  39 46        mov r1, r7
0803C39A  05 46        mov r5, r0
0803C39C  98 20        movs r0, #152   ; 0x98
0803C39E  2a f0 6e fd  bl 8066e7e
0803C3A2  66 76        strb r6, [r4, #25]
0803C3A4  28 46        mov r0, r5
0803C3A6  f8 bd        pop {r3, r4, r5, r6, r7, pc}
0803C3A8  63 76        strb r3, [r4, #25]
0803C3AA  20 46        mov r0, r4
0803C3AC  29 f0 68 fa  bl 8065880
0803C3B0  05 46        mov r5, r0
0803C3B2  98 20        movs r0, #152   ; 0x98
0803C3B4  2a f0 07 fe  bl 8066fc6
0803C3B8  00 28        cmp r0, #0
0803C3BA  f2 d0        beq.n 803c3a2
0803C3BC  00 21        movs r1, #0
0803C3BE  ed e7        b.n 803c39c
0803C3C0  34 cc 03 08  .word 0x0803cc34
```

```
0803C1AC  38 b5        push {r3, r4, r5, lr}
0803C1AE  45 7e        ldrb r5, [r0, #25]
0803C1B0  0c 2d        cmp r5, #12
0803C1B2  04 46        mov r4, r0
0803C1B4  28 46        mov r0, r5
0803C1B6  9c bf        itt ls
0803C1B8  03 48        ldrls r0, [pc, #12] @ (803c1c8)
0803C1BA  40 5d        ldrbls r0, [r0, r5]
0803C1BC  60 76        strb r0, [r4, #25]
0803C1BE  20 46        mov r0, r4
0803C1C0  29 f0 6d fb  bl 806589e
0803C1C4  65 76        strb r5, [r4, #25]
0803C1C6  38 bd        pop {r3, r4, r5, pc}
0803C1C8  34 cc 03 08  .word 0x0803cc34
```

```
0803C35A  38 b5        push {r3, r4, r5, lr}
0803C35C  05 69        ldr r5, [r0, #16]
0803C35E  0c 2d        cmp r5, #12
0803C360  04 46        mov r4, r0
0803C362  28 46        mov r0, r5
0803C364  9c bf        itt ls
0803C366  04 48        ldrls r0, [pc, #16] @ (803c378)
0803C368  40 5d        ldrbls r0, [r0, r5]
0803C36A  20 61        str r0, [r4, #16]
0803C36C  20 46        mov r0, r4
0803C36E  32 f0 b0 fc  bl 806ecd2
0803C372  25 61        str r5, [r4, #16]
0803C374  38 bd        pop {r3, r4, r5, pc}
0803C376  00 bf        nop
0803C378  34 cc 03 08  .word 0x0803cc34
```

```
0803C270  70 b5        push {r4, r5, r6, lr}
0803C272  0d 46        mov r5, r1
0803C274  16 46        mov r6, r2
0803C276  32 f0 5e fa  bl 806e736
0803C27A  04 46        mov r4, r0
0803C27C  ff f7 a6 ff  bl 803c1cc
0803C280  28 b1        cbz r0, 803c28e
0803C282  46 f6 e0 72  movw r2, #28640   ; 0x6fe0
0803C286  31 46        mov r1, r6
0803C288  28 46        mov r0, r5
0803C28A  ff f7 d9 ff  bl 803c240
0803C28E  20 46        mov r0, r4
0803C290  70 bd        pop {r4, r5, r6, pc}
```

```
0803C3C4  70 b5        push {r4, r5, r6, lr}
0803C3C6  29 f0 c5 fc  bl 8065d54                        what the call went to before
0803C3CA  e0 b1        cbz r0, 803c406
0803C3CC  02 68        ldr r2, [r0, #0]                  the table the row must have
0803C3CE  0e 4b        ldr r3, [pc, #56] @ (803c408)
0803C3D0  9a 42        cmp r2, r3
0803C3D2  18 d1        bne.n 803c406
0803C3D4  43 69        ldr r3, [r0, #20]                 its page, and the option set of the page
0803C3D6  0d 4a        ldr r2, [pc, #52] @ (803c40c)
0803C3D8  d9 68        ldr r1, [r3, #12]
0803C3DA  0c 68        ldr r4, [r1, #0]
0803C3DC  94 42        cmp r4, r2
0803C3DE  12 d1        bne.n 803c406
0803C3E0  9a 69        ldr r2, [r3, #24]
0803C3E2  0b 4b        ldr r3, [pc, #44] @ (803c410)
0803C3E4  0b 60        str r3, [r1, #0]
0803C3E6  0b 4d        ldr r5, [pc, #44] @ (803c414)     the rows of the page get the table with entry 4 replaced
0803C3E8  03 f1 40 01  add.w r1, r3, #64   ; 0x40
0803C3EC  01 60        str r1, [r0, #0]
0803C3EE  c4 33        adds r3, #196   ; 0xc4
0803C3F0  11 1f        subs r1, r2, #4
0803C3F2  30 32        adds r2, #48   ; 0x30
0803C3F4  51 f8 04 4f  ldr.w r4, [r1, #4]!
0803C3F8  1c b1        cbz r4, 803c402
0803C3FA  26 68        ldr r6, [r4, #0]
0803C3FC  ae 42        cmp r6, r5
0803C3FE  08 bf        it eq
0803C400  23 60        streq r3, [r4, #0]
0803C402  91 42        cmp r1, r2
0803C404  f6 d1        bne.n 803c3f4
0803C406  70 bd        pop {r4, r5, r6, pc}
0803C408  14 37 0f 08  .word 0x080f3714
0803C40C  7c 56 0f 08  .word 0x080f567c
0803C410  4c cc 03 08  .word 0x0803cc4c
0803C414  54 43 0f 08  .word 0x080f4354
```

```
0803C292  38 b5        push {r3, r4, r5, lr}
0803C294  04 7c        ldrb r4, [r0, #16]
0803C296  05 46        mov r5, r0
0803C298  24 09        lsrs r4, r4, #4
0803C29A  32 f0 15 f9  bl 806e4c8
0803C29E  ff f7 95 ff  bl 803c1cc
0803C2A2  20 b1        cbz r0, 803c2ae
0803C2A4  00 22        movs r2, #0
0803C2A6  10 21        movs r1, #16
0803C2A8  28 46        mov r0, r5
0803C2AA  32 f0 02 f9  bl 806e4b2
0803C2AE  2b 7c        ldrb r3, [r5, #16]
0803C2B0  84 ea 13 10  eor.w r0, r4, r3, lsr #4
0803C2B4  00 f0 01 00  and.w r0, r0, #1
0803C2B8  38 bd        pop {r3, r4, r5, pc}
```

```
0803C2BA  38 b5        push {r3, r4, r5, lr}
0803C2BC  05 7c        ldrb r5, [r0, #16]
0803C2BE  04 46        mov r4, r0
0803C2C0  98 20        movs r0, #152   ; 0x98
0803C2C2  2d 09        lsrs r5, r5, #4
0803C2C4  2a f0 7f fe  bl 8066fc6
0803C2C8  48 b1        cbz r0, 803c2de
0803C2CA  40 f2 0d 20  movw r0, #525   ; 0x20d
0803C2CE  2a f0 7a fe  bl 8066fc6
0803C2D2  01 28        cmp r0, #1
0803C2D4  03 d0        beq.n 803c2de
0803C2D6  00 21        movs r1, #0
0803C2D8  98 20        movs r0, #152   ; 0x98
0803C2DA  2a f0 d0 fd  bl 8066e7e
0803C2DE  20 46        mov r0, r4
0803C2E0  32 f0 f2 f8  bl 806e4c8
0803C2E4  ff f7 72 ff  bl 803c1cc
0803C2E8  02 46        mov r2, r0
0803C2EA  18 b9        cbnz r0, 803c2f4
0803C2EC  10 21        movs r1, #16
0803C2EE  20 46        mov r0, r4
0803C2F0  32 f0 df f8  bl 806e4b2
0803C2F4  23 7c        ldrb r3, [r4, #16]
0803C2F6  85 ea 13 10  eor.w r0, r5, r3, lsr #4
0803C2FA  00 f0 01 00  and.w r0, r0, #1
0803C2FE  38 bd        pop {r3, r4, r5, pc}
```

```
0803C332  f8 b5        push {r3, r4, r5, r6, r7, lr}
0803C334  07 46        mov r7, r0
0803C336  0d 46        mov r5, r1
0803C338  16 46        mov r6, r2
0803C33A  2a f0 e1 f8  bl 8066500
0803C33E  bb 69        ldr r3, [r7, #24]
0803C340  01 2b        cmp r3, #1
0803C342  04 46        mov r4, r0
0803C344  40 f2 3f 12  movw r2, #319   ; 0x13f
0803C348  28 46        mov r0, r5
0803C34A  18 bf        it ne
0803C34C  4f f4 9f 72  movne.w r2, #318   ; 0x13e
0803C350  31 46        mov r1, r6
0803C352  ff f7 75 ff  bl 803c240
0803C356  20 46        mov r0, r4
0803C358  f8 bd        pop {r3, r4, r5, r6, r7, pc}
```

```
0803C418  38 b5        push {r3, r4, r5, lr}
0803C41A  05 46        mov r5, r0
0803C41C  29 b1        cbz r1, 803c42a
0803C41E  0d 4b        ldr r3, [pc, #52] @ (803c454)
0803C420  0a 68        ldr r2, [r1, #0]
0803C422  9a 42        cmp r2, r3
0803C424  04 bf        itt eq
0803C426  0c 4b        ldreq r3, [pc, #48] @ (803c458)
0803C428  0b 60        streq r3, [r1, #0]
0803C42A  28 46        mov r0, r5
0803C42C  28 f0 2e fd  bl 8064e8c
0803C430  1c 20        movs r0, #28
0803C432  27 f0 93 fc  bl 8063d5c
0803C436  04 46        mov r4, r0
0803C438  58 b1        cbz r0, 803c452
0803C43A  99 21        movs r1, #153   ; 0x99
0803C43C  00 22        movs r2, #0
0803C43E  2a f0 0d f8  bl 806645c
0803C442  06 4b        ldr r3, [pc, #24] @ (803c45c)
0803C444  23 60        str r3, [r4, #0]
0803C446  21 46        mov r1, r4
0803C448  28 46        mov r0, r5
0803C44A  bd e8 38 40  ldmia.w sp!, {r3, r4, r5, lr}
0803C44E  28 f0 1d bd  b.w 8064e8c
0803C452  38 bd        pop {r3, r4, r5, pc}
0803C454  14 37 0f 08  .word 0x080f3714
0803C458  7c cd 03 08  .word 0x0803cd7c
0803C45C  00 ce 03 08  .word 0x0803ce00
```

```
0803C300  38 b5        push {r3, r4, r5, lr}
0803C302  04 7c        ldrb r4, [r0, #16]
0803C304  05 46        mov r5, r0
0803C306  24 09        lsrs r4, r4, #4
0803C308  32 f0 de f8  bl 806e4c8
0803C30C  ff f7 5e ff  bl 803c1cc
0803C310  48 b1        cbz r0, 803c326
0803C312  99 20        movs r0, #153   ; 0x99
0803C314  2a f0 57 fe  bl 8066fc6
0803C318  01 28        cmp r0, #1
0803C31A  02 46        mov r2, r0
0803C31C  03 d1        bne.n 803c326
0803C31E  10 21        movs r1, #16
0803C320  28 46        mov r0, r5
0803C322  32 f0 c6 f8  bl 806e4b2
0803C326  2b 7c        ldrb r3, [r5, #16]
0803C328  84 ea 13 10  eor.w r0, r4, r3, lsr #4
0803C32C  00 f0 01 00  and.w r0, r0, #1
0803C330  38 bd        pop {r3, r4, r5, pc}
```

```
0803C460  29 b1        cbz r1, 803c46e
0803C462  04 4b        ldr r3, [pc, #16] @ (803c474)
0803C464  0a 68        ldr r2, [r1, #0]
0803C466  9a 42        cmp r2, r3
0803C468  04 bf        itt eq
0803C46A  03 4b        ldreq r3, [pc, #12] @ (803c478)
0803C46C  0b 60        streq r3, [r1, #0]
0803C46E  28 f0 0d bd  b.w 8064e8c
0803C472  00 bf        nop
0803C474  b8 2b 0f 08  .word 0x080f2bb8
0803C478  84 ce 03 08  .word 0x0803ce84
```

The therapy entry points (the rules are compiled into `fp_flat_step`; its first lines are shown,
the rest is in `payload/apapfp.lst`, and `src/apapfp.c` is the readable form):

```
0803C180  09 4b        ldr r3, [pc, #36] @ (803c1a8)
0803C182  d3 f8 bc 24  ldr.w r2, [r3, #1212]   ; 0x4bc
0803C186  02 f0 0f 02  and.w r2, r2, #15
0803C18A  0a 2a        cmp r2, #10
0803C18C  0a d1        bne.n 803c1a4
0803C18E  18 68        ldr r0, [r3, #0]
0803C190  d3 f8 b4 34  ldr.w r3, [r3, #1204]   ; 0x4b4
0803C194  c0 1a        subs r0, r0, r3
0803C196  c0 f3 0b 00  ubfx r0, r0, #0, #12
0803C19A  32 28        cmp r0, #50   ; 0x32
0803C19C  8c bf        ite hi
0803C19E  00 20        movhi r0, #0
0803C1A0  01 20        movls r0, #1
0803C1A2  70 47        bx lr
0803C1A4  00 20        movs r0, #0
0803C1A6  70 47        bx lr
0803C1A8  50 e7 00 20  .word 0x2000e750
```

```
0803C47C  2d e9 f0 4f  stmdb sp!, {r4, r5, r6, r7, r8, r9, sl, fp, lr}
0803C480  2d ed 06 8b  vpush {d8-d10}
0803C484  9f b0        sub sp, #124   ; 0x7c
0803C486  05 46        mov r5, r0
0803C488  ff f7 a0 fe  bl 803c1cc
0803C48C  38 b9        cbnz r0, 803c49e
0803C48E  28 46        mov r0, r5
0803C490  1f b0        add sp, #124   ; 0x7c
0803C492  bd ec 06 8b  vpop {d8-d10}
0803C496  bd e8 f0 4f  ldmia.w sp!, {r4, r5, r6, r7, r8, r9, sl, fp, lr}
0803C49A  7a f0 c9 be  b.w 80b7230
0803C49E  b0 4c        ldr r4, [pc, #704] @ (803c760)
0803C4A0  28 46        mov r0, r5
0803C4A2  04 f5 90 66  add.w r6, r4, #1152   ; 0x480
```

```
0803CB88  08 b5        push {r3, lr}
0803CB8A  76 f0 fd f9  bl 80b2f88
0803CB8E  ff f7 1d fb  bl 803c1cc
0803CB92  10 b1        cbz r0, 803cb9a
0803CB94  01 4b        ldr r3, [pc, #4] @ (803cb9c)
0803CB96  00 22        movs r2, #0
0803CB98  1a 60        str r2, [r3, #0]
0803CB9A  08 bd        pop {r3, pc}
0803CB9C  9c ec 00 20  .word 0x2000ec9c
```

```
0803CBA0  08 b5        push {r3, lr}
0803CBA2  7c f0 a7 fd  bl 80b96f4
0803CBA6  ff f7 11 fb  bl 803c1cc
0803CBAA  18 b1        cbz r0, 803cbb4
0803CBAC  02 4b        ldr r3, [pc, #8] @ (803cbb8)
0803CBAE  00 22        movs r2, #0
0803CBB0  c3 f8 a4 22  str.w r2, [r3, #676]   ; 0x2a4
0803CBB4  08 bd        pop {r3, pc}
0803CBB6  00 bf        nop
0803CBB8  50 e7 00 20  .word 0x2000e750
```

```
0803CBBC  38 b5        push {r3, r4, r5, lr}
0803CBBE  2d ed 02 8b  vpush {d8}
0803CBC2  05 46        mov r5, r0
0803CBC4  ff f7 02 fb  bl 803c1cc
0803CBC8  48 b1        cbz r0, 803cbde
0803CBCA  ff f7 d9 fa  bl 803c180
0803CBCE  30 b1        cbz r0, 803cbde
0803CBD0  17 4c        ldr r4, [pc, #92] @ (803cc30)
0803CBD2  d4 f8 c4 34  ldr.w r3, [r4, #1220]   ; 0x4c4
0803CBD6  9b 0b        lsrs r3, r3, #14
0803CBD8  07 ee 90 3a  vmov s15, r3
0803CBDC  06 d1        bne.n 803cbec
0803CBDE  bd ec 02 8b  vpop {d8}
0803CBE2  28 46        mov r0, r5
0803CBE4  bd e8 38 40  ldmia.w sp!, {r3, r4, r5, lr}
0803CBE8  7d f0 34 b8  b.w 80b9c54
0803CBEC  04 f2 1c 54  addw r4, r4, #1308   ; 0x51c
0803CBF0  94 ed 00 8a  vldr s16, [r4]
0803CBF4  fa ee c9 7a  vcvt.f32.s32 s15, s15, #14
0803CBF8  b1 ee 00 7a  vmov.f32 s14, #16   ; 0x40800000  4.0
0803CBFC  78 ee 67 7a  vsub.f32 s15, s16, s15
0803CC00  f4 ee c7 7a  vcmpe.f32 s15, s14
0803CC04  f1 ee 10 fa  vmrs APSR_nzcv, fpscr
0803CC08  08 d5        bpl.n 803cc1c
0803CC0A  b4 ee c7 8a  vcmpe.f32 s16, s14
0803CC0E  f1 ee 10 fa  vmrs APSR_nzcv, fpscr
0803CC12  54 bf        ite pl
0803CC14  f0 ee 47 7a  vmovpl.f32 s15, s14
0803CC18  f0 ee 48 7a  vmovmi.f32 s15, s16
0803CC1C  c4 ed 00 7a  vstr s15, [r4]
0803CC20  28 46        mov r0, r5
0803CC22  7d f0 17 f8  bl 80b9c54
0803CC26  84 ed 00 8a  vstr s16, [r4]
0803CC2A  bd ec 02 8b  vpop {d8}
0803CC2E  38 bd        pop {r3, r4, r5, pc}
0803CC30  50 e7 00 20  .word 0x2000e750
```

### 7.6 Variant `from_v26/`

All its regions (bytes of the v26 → v27 pair; the checker of this file does not read this table):

| Region | Address | Bytes | Before | After |
|---|---|---|---|---|
| var_rcf_descriptor | 0x08005C4C | 28 | 870000000801de00060000001800000001000000000001000100de00 | 070000000801de00000000000100000000000000000001000100de00 |
| var_rcm_descriptor | 0x08005C68 | 28 | 870000000801de00060000001800000001000000000001000100de00 | 070000000801b46f010000000100000000000000000001000100de00 |
| mode_option_count | 0x0800858D | 1 | 0d | 0e |
| mode_option_strings | 0x08008594 | 2 | 1473 | d46f |
| new_strings | 0x0803C000 | 125 | erased | see `from_v26/patch.json` |
| mode_option_records | 0x0803C100 | 112 | erased | see `from_v26/patch.json` |
| payload_code | 0x0803C180 | 5124 | erased | `payload/apapfp_code.bin` of `from_v26/` |
| list_capacity | 0x08061FBA | 1 | 56 | 57 |
| hook_mode | 0x08062058 | 4 | dcf7eefd | daf7b4f9 |
| hook_response | 0x08062442 | 4 | 02f023fd | d9f7e9ff |
| hook_start | 0x080624C4 | 4 | 02f0e2fc | d9f7ccff |
| kpap_registry_mask | 0x080637D2 | 4 | 03000000 | 07080000 |
| menu_registry_record | 0x080637F6 | 8 | erased | 7f01990002000000 |
| step_sum | 0x080F88B4 | 4 | 559c0b08 | bdcb0308 |
| step_flat | 0x080F8B18 | 4 | 25e10308 | 7dc40308 |
| step_apnea | 0x080F8D58 | 4 | 2de50308 | a1cb0308 |
| step_snore | 0x080F92B0 | 4 | c9e40308 | 89cb0308 |
| step_final | 0x080F93D0 | 4 | 3df40308 | 71cc0308 |

What differs from the variant `.`:

- Mode: 13 → 14 options; the records at `0x0803C100` are 14, option 2 being a new record with the
  text "APAP Löw" (its index array at `0x0803C020`, "APAP F&P" at `0x0803C030`).
- `hook_mode` replaces the hook of the Mode PCV package, which `fp_hook_mode` calls; the list
  capacity goes 86 → 87 and the registry record is written at `0x080637F6`.
- The first three step pointers held the entry points of the APAP Lowenstein package.
- The payload is 5124 bytes (`0x0803C180`–`0x0803D583`, SHA-1 `236d0d76142f4016564342f1269dcdd986c99190`,
  124 bytes of the area left): `src/kpap_modes.c` is linked in, `km_pressure_final` at
  `0x0803CC70`, and the tables come after it.
- `step_final` and `kpap_registry_mask` (section 6.6) exist only here.

## 8. Tests

### 8.1 Unit test in Unicorn

`tools/unit_test_apapfp.py <image> <payload symbol file> [<input image>]` executes the injected
routines from the image, one pass of the four module steps per 100 ms, and compares **on every
pass** with `tools/fp_model.py`: the level (float `0xA2`), the eight state words, the floor given to
the factory sum routine and the floor left afterwards. Whatever an earlier package put at the same
pointers runs too. Stand-ins replace only what needs the running machine: the settings (a table),
the four factory step routines, the factory final command, the factory load / store of an option,
and the patient (a flow wave).

Output on `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-APAPFP.bin`:

```
image: 13 Mode options ; APAP F&P present
ok   control (Mode AutoSet, flag clear): state words untouched, factory steps run, components kept  [calls [300, 300, 300, 300] ; 0xA2 2.40 ; floor 7.00]
ok   control (Mode CPAP, flag set): state words untouched, factory steps run, components kept  [calls [300, 300, 300, 300] ; 0xA2 2.40 ; floor 7.00]
ok   control (Mode S, flag set): state words untouched, factory steps run, components kept  [calls [300, 300, 300, 300] ; 0xA2 2.40 ; floor 7.00]
ok   start at the awake pressure, first flow limitation: payload = model on every pass (1400 passes)
ok     start: target 4.0 from the first pass until the event  [pass 300: 4.000]
ok     third limited breath: +0.5 and return at 0.12 cmH2O/s to 7.5  [starts at pass 697 ; rate 0.1202 ; max 7.500]
ok   decay: payload = model on every pass (1700 passes)
ok     R1: 150 s without events -> -0.5 (7.5 -> 7.0), no further  [end 7.000]
ok     R2: 2 limited breaths in a row -> 7.0  [end 7.000 ; differing passes 0]
ok     R2: 3 limited breaths in a row -> 7.5  [end 7.500 ; differing passes 0]
ok     R2: 4 limited breaths in a row -> 7.5  [end 7.500 ; differing passes 0]
ok     R2: 5 limited breaths in a row -> 8.0  [end 8.000 ; differing passes 0]
ok     R2: 7 limited breaths in a row -> 8.5  [end 8.500 ; differing passes 0]
ok     R2: limited breaths in pairs separated by a normal breath -> no step  [end 7.000]
ok     R3: five hypopneas from 7.0 -> 8, 9, 10, then no answer  [[8.0, 9.0, 10.0, 10.0, 10.0]]
ok     R4: isolated apnea no answer ; apneas within 150 s +1 each ; pause of 5 min after three answers  [[5.0, 5.0, 5.0, 6.0, 7.0, 8.0, 8.0, 8.0, 7.0, 8.0] differing 0]
ok     R6: the level stops at Max Pressure (7.0 -> 8.0 -> 8.2)  [8.000 8.200]
ok     R9: during the settling time events are not answered, the awake pressure holds ; afterwards the event is answered  [pass 250 4.000 ; max 8.000]
ok     R8: Ramp Time on -> the session starts at Min Pressure  [pass 100 7.000]
ok     R8: SensAwake Off -> the session starts at Min Pressure  [pass 100 7.000]
ok     R8: Start Pressure = Min Pressure -> the session starts at Min Pressure  [pass 100 7.000]
ok   SensAwake: detection, descent, stay, event, return: payload = model on every pass (7500 passes)
ok     R7: asleep and regular for 150 s -> no descent
ok     R7: descent starts within 60 s of the irregular breathing, at 0.025 to 0.05 cmH2O/s  [pass 1690 ; rate 0.0243]
ok     R7: reaches the Start Pressure (6.0) and stays there for 6 min, until the event  [at pass 2089]
ok     R7: the event brings the pressure back to 7.5 at 0.12 cmH2O/s  [max 7.500]
ok   SensAwake: descent given up: payload = model on every pass (4500 passes)
ok     R7b: descent stops about 20 breaths after the breathing settles, pressure back at 7.0  [lowest 4.202 at pass 1898 ; end 7.000]
ok     SensAwake switched Off at the awake pressure -> back to Min Pressure at 0.12 cmH2O/s  [rate 0.1202]
ok     a gap of 5 s in the passes: the state starts again (8.0 -> 7.0)  [8.000 7.000]
ok   night (40 min, random events, irregular stretches, SensAwake toggled): payload = model on every pass (24000 passes)
ok     the night exercised the rules  [detections 8 ; steps up 11 ; pressure 4.40 .. 12.50]
   page order: CPAP, AutoSet, AutoSet for Her, APAP, APAP F&P, S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC
ok   menu: each of the 12 factory modes, stored, is shown at its position of the new order
ok   menu: choosing each of the 12 positions stores that factory mode, flag clear, and the page keeps the position
ok   menu: stored AutoSet + flag is shown at position 4 (APAP F&P, after APAP)  [position 4]
ok   menu: choosing APAP F&P stores Mode = AutoSet + flag ; the factory store never sees option 12  [Mode 1 flag 1 commits [1]]
ok   menu: choosing AutoSet from APAP F&P clears the flag
ok   menu: choosing iVAPS from APAP F&P stores Mode 9 and clears the flag
ok   menu: a stored option 12 (must never happen) is put right: Mode = AutoSet + flag
ok   menu: drawing the row at each position of the page gives the factory the option of that position, then puts the position back  [[0, 1, 11, 2, 12, 3, 4, 5, 6, 7, 8, 9, 10]]
ok   menu: the text of the option being shown is fetched by the option of the position  [[0, 1, 11, 2, 12, 3, 4, 5, 6, 7, 8, 9, 10]]
RESULT: ALL PASSED (41 checks, 0 failed)
```

Output on the v27 image (third argument: v26):

```
image: 14 Mode options ; APAP F&P present
ok   control (Mode AutoSet, flag clear): state words untouched, factory steps run, components kept  [calls [300, 300, 300, 300] ; 0xA2 2.40 ; floor 7.00]
ok   control (Mode CPAP, flag set): state words untouched, factory steps run, components kept  [calls [300, 300, 300, 300] ; 0xA2 2.40 ; floor 7.00]
ok   control (Mode S, flag set): state words untouched, factory steps run, components kept  [calls [300, 300, 300, 300] ; 0xA2 2.40 ; floor 7.00]
ok   start at the awake pressure, first flow limitation: payload = model on every pass (1400 passes)
ok     start: target 4.0 from the first pass until the event  [pass 300: 4.000]
ok     third limited breath: +0.5 and return at 0.12 cmH2O/s to 7.5  [starts at pass 697 ; rate 0.1202 ; max 7.500]
ok   decay: payload = model on every pass (1700 passes)
ok     R1: 150 s without events -> -0.5 (7.5 -> 7.0), no further  [end 7.000]
ok     R2: 2 limited breaths in a row -> 7.0  [end 7.000 ; differing passes 0]
ok     R2: 3 limited breaths in a row -> 7.5  [end 7.500 ; differing passes 0]
ok     R2: 4 limited breaths in a row -> 7.5  [end 7.500 ; differing passes 0]
ok     R2: 5 limited breaths in a row -> 8.0  [end 8.000 ; differing passes 0]
ok     R2: 7 limited breaths in a row -> 8.5  [end 8.500 ; differing passes 0]
ok     R2: limited breaths in pairs separated by a normal breath -> no step  [end 7.000]
ok     R3: five hypopneas from 7.0 -> 8, 9, 10, then no answer  [[8.0, 9.0, 10.0, 10.0, 10.0]]
ok     R4: isolated apnea no answer ; apneas within 150 s +1 each ; pause of 5 min after three answers  [[5.0, 5.0, 5.0, 6.0, 7.0, 8.0, 8.0, 8.0, 7.0, 8.0] differing 0]
ok     R6: the level stops at Max Pressure (7.0 -> 8.0 -> 8.2)  [8.000 8.200]
ok     R9: during the settling time events are not answered, the awake pressure holds ; afterwards the event is answered  [pass 250 4.000 ; max 8.000]
ok     R8: Ramp Time on -> the session starts at Min Pressure  [pass 100 7.000]
ok     R8: SensAwake Off -> the session starts at Min Pressure  [pass 100 7.000]
ok     R8: Start Pressure = Min Pressure -> the session starts at Min Pressure  [pass 100 7.000]
ok   SensAwake: detection, descent, stay, event, return: payload = model on every pass (7500 passes)
ok     R7: asleep and regular for 150 s -> no descent
ok     R7: descent starts within 60 s of the irregular breathing, at 0.025 to 0.05 cmH2O/s  [pass 1690 ; rate 0.0243]
ok     R7: reaches the Start Pressure (6.0) and stays there for 6 min, until the event  [at pass 2089]
ok     R7: the event brings the pressure back to 7.5 at 0.12 cmH2O/s  [max 7.500]
ok   SensAwake: descent given up: payload = model on every pass (4500 passes)
ok     R7b: descent stops about 20 breaths after the breathing settles, pressure back at 7.0  [lowest 4.202 at pass 1898 ; end 7.000]
ok     SensAwake switched Off at the awake pressure -> back to Min Pressure at 0.12 cmH2O/s  [rate 0.1202]
ok     a gap of 5 s in the passes: the state starts again (8.0 -> 7.0)  [8.000 7.000]
ok   night (40 min, random events, irregular stretches, SensAwake toggled): payload = model on every pass (24000 passes)
ok     the night exercised the rules  [detections 8 ; steps up 11 ; pressure 4.40 .. 12.50]
ok   kpap: Mode AutoSet, KPAP On: relief is given (command 10.0 -> lowest 5.00) with the three words of KairosPAP  [FC474E40 3B80A480 4AD1104C 70000065 70000067 70000068]
ok   kpap: Mode AutoSet: the commands are, bit for bit, those of the input image (this package adds nothing there)
ok   kpap: APAP F&P (Mode AutoSet + flag), KPAP On: the same relief as in AutoSet
ok   kpap: Mode AutoSet for Her, KPAP On: the commands are, bit for bit, those of Mode AutoSet ; the words of KairosPAP are not touched, the other three hold the state  [70000008 70000041 70000021 FC474E40 3B80A480 4AD1104C]
ok   kpap: Mode AutoSet for Her, KPAP Off: factory command on every pass, no word touched
ok   kpap: Mode APAP, KPAP On: the commands are, bit for bit, those of Mode AutoSet ; the words of KairosPAP are not touched, the other three hold the state  [70000008 70000041 70000021 FC474E40 3B80A480 4AD1104C]
ok   kpap: Mode APAP, KPAP Off: factory command on every pass, no word touched
ok   kpap: Mode S, KPAP On: factory command on every pass, no word touched
ok   kpap: Mode ASV, KPAP On: factory command on every pass, no word touched
ok   kpap: Mode iVAPS, KPAP On: factory command on every pass, no word touched
ok   kpap: Mode AutoSet for Her but CPAP running mode, KPAP On: factory command on every pass, no word touched
ok   kpap: Mode AutoSet for Her at 5 cmH2O: no relief (the layer gives none at 5 and below)
ok   kpap: APAP F&P engine with KPAP On: payload = model on every pass (900 passes)
ok     kpap: with the engine at 9.0 cmH2O KPAP takes up to 4.00 cmH2O off the command ; the engine state is not disturbed  [engine target at the end 9.000]
   page order: CPAP, AutoSet, AutoSet for Her, APAP, APAP F&P, S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC, PCV
ok   menu: each of the 12 factory modes, stored, is shown at its position of the new order
ok   menu: choosing each of the 12 positions stores that factory mode, flag clear, and the page keeps the position
ok   menu: stored AutoSet + flag is shown at position 4 (APAP F&P, after APAP)  [position 4]
ok   menu: choosing APAP F&P stores Mode = AutoSet + flag ; the factory store never sees option 13  [Mode 1 flag 1 commits [1]]
ok   menu: choosing AutoSet from APAP F&P clears the flag
ok   menu: choosing iVAPS from APAP F&P stores Mode 9 and clears the flag
ok   menu: a stored option 13 (must never happen) is put right: Mode = AutoSet + flag
ok   menu (with PCV): choosing PCV (last position) from APAP F&P stores Mode = PAC + PCV flag and clears the APAP F&P flag  [Mode 10 PCV 1 FP 0 commits [10]]
ok   menu (with PCV): stored PAC + PCV flag is shown at the PCV position
ok   menu (with PCV): choosing APAP F&P from PCV clears the PCV flag  [Mode 1 PCV 0 FP 1]
ok   menu: drawing the row at each position of the page gives the factory the option of that position, then puts the position back  [[0, 1, 11, 2, 13, 3, 4, 5, 6, 7, 8, 9, 10, 12]]
ok   menu: the text of the option being shown is fetched by the option of the position  [[0, 1, 11, 2, 13, 3, 4, 5, 6, 7, 8, 9, 10, 12]]
RESULT: ALL PASSED (58 checks, 0 failed)
```

On an image without the patch (v26) the test says so:

```
image: 13 Mode options ; APAP F&P NOT present
ok   image without the patch: nothing to run (state words untouched, factory steps run)
RESULT: ALL PASSED (1 checks, 0 failed)
```

What it does not show: the factory detectors (they are stand-ins here), the factory ramp and EPR
(not in the loop of this test; section 6.1 was measured separately), a leak, a real patient.

### 8.2 Machine emulator

The two output images were started in a machine emulator (the whole firmware runs; the dial and the
keys are scripted; there is no patient and no blower). Every run below ended without a fault. The
frames are in `screens/`.

**v27 (`from_v26/`).**

| Run | What was done | Result | Frames |
|---|---|---|---|
| page | Mode page opened, walked to the top and to the bottom, one frame per step, then back to ASV and stored | the 14 rows in the new order, "APAP Löw" in place of "APAP", the current mode marked at its position; Mode still ASV at the end. The routine that draws a row ran 110 times, load and store once each | `01`, `02` |
| APAP F&P | chosen on the page, stored, 12 steps down the list | Mode row "APAP F&P"; Max Pressure, Min Pressure, KPAP, Mask, Comfort, **SensAwake On**, Ramp Time Off, **Start Pressure 4.0**, EPR Off, Accessories… No Response row | `03`–`06` |
| SensAwake | row pressed, one step back, pressed | edit in place: On, then Off; stored Off; the list then reads SensAwake Off, Ramp Time Off, EPR Off: the Start Pressure row is gone | `07`–`10` |
| reopen | page opened again, AutoSet chosen | the page opens with APAP F&P marked; after AutoSet the Mode row reads AutoSet and the list has Response Standard, Ramp Time, EPR again, no SensAwake, no Start Pressure | `11`–`14` |
| AutoSet for Her | chosen, 8 steps down | Max Pressure, Min Pressure, **KPAP**, Roof 12cmH₂O, Mask | `15` |
| APAP Löw | chosen, 8 steps down | Mode row "APAP Löw"; Max Pressure, Min Pressure, APAP std, **KPAP** | `16`, `17` |
| PCV | chosen (last row of the page), 8 steps down | Mode row "PCV"; IPAP, EPAP, Resp. Rate, Ti, Trigger, Target Vt, Mask: the Mode PCV package works through the chain | `18`, `19` |
| therapy, APAP F&P | APAP F&P; Min Pressure edited from 4.0 to 7.0 on its row; therapy started; 6 s | see below | `20`, `21` |
| therapy, AutoSet (control) | the same with Mode AutoSet | see below | `22` |

Therapy, read from the RAM at the end of the run (Min Pressure 7.0, Start Pressure 4.0, SensAwake
On, Ramp Time Off, no patient):

| | APAP F&P | AutoSet (control) |
|---|---|---|
| Calls of the four injected step routines | 60 each | 60 each (they only pass on) |
| Calls of the factory sum routine / of the final command | 60 / 602 | 60 / 601 |
| Automatic pressure, float `0x28` | **4.000** | 7.000 |
| Therapy pressure, float `0x2D`, and final command, float `0x2A` | 4.000 | 6.000, on its way up to 7 |
| Floor, float `0xC9`, after the sum | 7.000 (put back) | 7.000 |
| State words | mark present, last pass 8 counts (80 ms) before the dump, SensAwake state "at the awake pressure", descent 3.0000 cmH₂O, baseline 300 ml | all eight 0: not touched |

The session starts at the Start Pressure, as rule R8 says, while the control goes to the minimum
pressure. In these 6 s the factory is still in its settling time and there is no breathing, so the
rules that answer events did not run here; they are covered by section 8.1.

**Base + APAP F&P (`.`).**

| Run | Result | Frames |
|---|---|---|
| page | the 13 rows in the new order (no PCV, option 2 still "APAP"); the script's last steps left the cursor on VAuto and stored it: the Mode row reads VAuto and the list is the VAuto list, so that position stores the right mode | `23`, `24` |
| APAP F&P | Mode row "APAP F&P"; Max Pressure, Min Pressure, Mask, Comfort, SensAwake On, Ramp Time Off, Start Pressure 4.0, EPR Off (this image has no KPAP row) | `25`, `26` |
| AutoSet (control) | Response Standard, Ramp Time Off, EPR Off; no SensAwake, no Start Pressure | `27` |
| therapy, APAP F&P, Min Pressure 7.0 | the four step routines 60 calls each, final command 601; float `0x28`, `0x2D`, `0x2A` = 4.000, floor back at 7.000, state present as in v27. The screen of this image names the running mode, AutoSet, as intended | `28` |

**Window memory.** Free bytes of the display library's block after start-up: 132 in v27 (236 in
v26) and 5592 in base + APAP F&P (5696 in the base image). That is two windows of 52 bytes: the
SensAwake row and the one more row of the Mode page. The KPAP row in two more modes, the new order
and the new name take none.

Not done in the machine emulator: a night of breathing (there is no patient model in it), the
other languages, the patient's own menu, and KPAP switched On in the two added modes with therapy
running (its computation is covered by section 8.1).

### 8.3 What was not tested

- Nothing was run on a device or on a person.
- The rules were not run against the ResMed detectors with breathing: in the machine emulator there
  is no patient, the factory stays in its settling time and no event occurs.
- R4 beyond one case, the limit of 10 cmH₂O, the pause of 5 min and R5 rest on documents, not on
  the card. R2's pace during long flow limitation is a choice.
- The detector of awakening was calibrated on one user's nights; its agreement with the device's
  marks is 37 % of the episodes.
- KPAP together with softPAP, and KPAP in Mode APAP and AutoSet for Her with breathing.
- Languages other than English: "SensAwake", "APAP F&P" and "APAP Löw" are the same in all.

## 9. Building and checking

- `python src/build_payload.py` compiles `apapfp.c` (and, for `from_v26`, `kpap_modes.c` with
  `kpap_step.inc`) for both variants with the symbols and definitions of `src/variants.json`, and
  checks that the result equals `payload/apapfp_code.bin` byte for byte and that the three hook
  instructions and the four or five pointers of `patch.json` follow from the symbol addresses.
  Compiler: arm-none-eabi-gcc 12.2, `-mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
  -Os`; `apapfp.c` with `-fsingle-precision-constant -ffp-contract=off -fno-strict-aliasing`,
  `kpap_modes.c` with the options of the KairosPAP package.
- `python tools/check_stack.py` checks both variants against the other packages of this folder: no
  byte of this patch inside the airbreak-plus payload area or inside another package's injected
  block, the injected code and the new records only over erased flash, the hooks leading into the
  injected code. The sites this patch shares with earlier packages are listed there: the two
  reclaimed descriptors, the Mode descriptor and the creation of the Mode row (Mode PCV), the list
  capacity, the end of the menu registry, the three step pointers (APAP Lowenstein), the final-command
  pointer and the KPAP registry record (KairosPAP).
- `python tools/check_readme.py README.md <base in> <base out> <base in> <base out>` checks every
  code line and table row of this file against the two images.

## 10. Checksums

The three block checksums (CRC-16, the last two bytes of each block) are recomputed by
`apply_patch.py`.

| Block | Checksum at | `.` before → after | `from_v26/` |
|---|---|---|---|
| Boot | `0x08003FFE` | `4fc7`, unchanged | unchanged |
| Configuration (`0x08004000`–`0x0803FFFF`) | `0x0803FFFE` | `dbb8` → `ca4b` | from ecaa to 9cf9 |
| Code (`0x08040000`–`0x080FFFFF`) | `0x080FFFFE` | `54fa` → `ffdc` | from 11e2 to 6389 |

3651 bytes differ between the base image and the patched one, and 5345 between v26 and
v27, 4 of them checksum bytes in each case.
