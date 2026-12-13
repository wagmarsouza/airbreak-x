# Mode PCV (pressure-controlled ventilation with a volume target) for SX567-0401 ASV

## Revision 2026-12-12

Only the variant `from_v25` changed, because its input changed (the KairosPAP and APAP Lowenstein packages before it
were revised): v25 `38799a16e40b6aba6e1b0ef055af209bd3c292f0` -> v26 `21de25a69fae00670f875bd200da40ffdecb8bfb`.
The source is the same; the payload of that variant differs only in the address of the routine it chains at the Mask
call (`lw_hook_mask` of the APAP Lowenstein package moved). The variant `.` gives the same output image as before
(`c174f6f4b79c4c42ce9f14e9b48473d6aae124b5`). Apply and revert were rerun on both variants; `src/build_payload.py`
and `tools/check_stack.py` pass.

### Input images, and what this patch needs from Airbreak and airbreak-plus

No variant can be applied to a factory image; `apply_patch.py` refuses any input whose SHA-1 is not the expected
one. From a factory image the shortest path is:

| Step | SHA-1 |
|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | `c174f6f4b79c4c42ce9f14e9b48473d6aae124b5` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the option set that produces it. This patch uses, of that
base, the custom-settings framework of airbreak-plus (the menu registry, reclaimed variables,
the hook at the Mask call) and the unlocked Mode list (Mode PAC, on which PCV is built). The breath timing of PCV
follows `breath.c` of the Airbreak project, as stated below. A factory image patched with a smaller airbreak-plus
option set was not tried.

## Revision 2026-11-23: the value "Off" of Target Vt follows the language

**Fixed.** With Target Vt at Off, the row showed the English word "Off" in every language (in Portuguese
"Vc Pret  Off", while the factory rows of the same list read "Desl"). The payload took those texts with the firmware routine at `0x0806D0CA`, which always returns the text of the first
language (English). It now calls `0x0806D09E`, the routine the factory code uses for the text of an option, which
returns the text of the language in use. Only the target of the calls changed: same size, same addresses, same
regions. The defect was found on the Mode HFT package (a Mode row that read "HFT" in Portuguese instead of "TAF")
and the same call was then found here.

| Variant | Input (SHA-1) | Output before | Output now |
|---|---|---|---|
| `.` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` | `1c483fa92f885abe2ae23c2c70806f1ac638677b` | `c174f6f4b79c4c42ce9f14e9b48473d6aae124b5` |
| `from_v25` (-> v26) | `56f53fb6f8bd3ff663922389d32f5cf2f983f113` | `055ff21924daebf1eb5ab2473a9ad3f7fb786f95` | `f0d75233acd7d6611d4553d1f400f58fd327ba1f` |

Payload: 1744 bytes at 0x0803EA10-0x0803F0DF in both variants, SHA-1 `97b20ca8ceb9f3b1df82f14ea7343b0cca847cc6` (`.`)
and `e159476f840ff4c182374e8a77c244bbcc4fb7b6` (`from_v25`); 12 regions, 2172 bytes.

**Checked** (a summary, not the full test set of this package): apply / revert on both variants;
`src/build_payload.py` (payload identical); `tools/check_stack.py`; `tools/unit_test_pcv.py` on both output images,
all checks ok. On screen, in the machine emulator, on the last image of the chain (v29, `4906ee7d...`), Mode PCV:
English "Target Vt  Off", Spanish "Apag", Portuguese "Vc Pret  Desl". German, Italian and Dutch cannot be selected on
the emulated machine (its Language page offers English, Français, Español, Português). Not run: any device.

> **State of this document.** This section is the newest and describes the files of the package as they are now;
> the sections below it were written for earlier builds. Where they give the SHA-1 of an output image, its
> checksums, the SHA-1 of a payload, or the address of the firmware routine that returns the text of a string
> (`0x0806D0CA` there), the numbers of this section are the ones that hold. `src/build_payload.py` and
> `tools/check_stack.py` pass on every variant.


## Revision 2026-11-22 c

No change to the PCV code. The `from_v25` variant is rebuilt because its input image changed (APAP Lowenstein, third
build of the day); the Mask call still chains to `lw_hook_mask` at 0x0803BB84.

| Variant | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| `.` | `60d7846b...` | `1c483fa9...` (unchanged) |
| `from_v25` (-> v26) | `56f53fb6f8bd3ff663922389d32f5cf2f983f113` | `055ff21924daebf1eb5ab2473a9ad3f7fb786f95` |

12 regions, 2172 bytes. Apply / revert, `src/build_payload.py` and `tools/check_stack.py` pass on both variants. The
PCV tests were not run again (only the final image v27 was tested, with the tests of the packages that changed).

> **State of this document.** This section is the newest and describes the files of the package as they are now;
> the sections below it were written for earlier builds. Where they give the SHA-1 of an output image, its
> checksums, byte counts, or the address or byte listing of a routine named here as changed or moved, the numbers
> of this section are the ones that hold. `src/build_payload.py` and `tools/check_stack.py` pass on every variant.


## Revision 2026-11-22 b

No change to the PCV code. The `from_v25` variant is rebuilt because its input image changed (APAP Lowenstein, second
build of the day): the Mask call it chains to is `lw_hook_mask`, which moved to 0x0803BB84 (was 0x0803E0D0).

| Variant | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| `.` | `60d7846b...` | `1c483fa9...` (unchanged) |
| `from_v25` (-> v26) | `88d4f6e2aa517a3f02f73fc511d067660baa6361` | `3ddca136cf75351ba17a28946b7b05754ba6b231` |

`from_v25` payload: 1744 bytes at 0x0803EA10-0x0803F0DF, SHA-1 `2f4e3a5a5cdf2a6dfea43c9750fd2adbcfffa62a`; 12 regions,
2172 bytes. Apply / revert, `src/build_payload.py` and `tools/check_stack.py` pass on both variants. The PCV tests
were not run again on this build (only the final image v27 was tested, with the tests of the packages that changed).

> **State of this document.** This section is the newest; the sections below it were written for earlier builds.
> Where they give the SHA-1 of an output image, its checksums, byte counts, or the address or byte listing of a
> routine named here as changed or moved, the numbers of this section are the ones that hold. `patch.json`,
> `payload/`, `src/` and `tools/` of every variant are those of this revision, and `src/build_payload.py` and
> `tools/check_stack.py` pass on them.


## Revision 2026-11-22

Only the variant `from_v25` changed, because its input changed (the APAP Lowenstein and KairosPAP packages were
revised): v25 `50a7c4219bf4be7b84ecd1f232c94bf1c97328b2` -> v26 `197dd00ac64bb6cbc5214facce85eba541317fcd` (checksums
eac5 / 77cb). The source and the base variant (`1c483fa92f885abe2ae23c2c70806f1ac638677b`) are unchanged; apply and
revert were rerun on both variants.

> **State of this document.** The sections below this one were written for the previous build. Where they give the
> SHA-1 of an output image, its checksums, the region count, or byte listings of a routine named here as changed or
> moved, the numbers of this revision are the ones that hold; `patch.json`, `payload/`, `src/` and `tools/` of every
> variant are those of this revision, and `src/build_payload.py` and `tools/check_stack.py` pass on them.


> **Proof of concept. Not for life support.** This is the PCV mode of the AirBreak project
> (osresearch/airbreak, `breath.c`, 2020), carried to the images of this folder, with the volume
> control that project listed as planned. The AirBreak authors wrote that their firmware was not
> approved for clinical use and was not to be used on a patient. The same holds here, and more so:
> **nothing in this patch was run on a device or on a person.** A CPAP blower has no expiratory
> valve, no oxygen control and none of the alarms of a ventilator, and this patch adds no alarm.

The patch adds a mode that runs the machine as a time-cycled, pressure-controlled ventilator:

- A 13th entry **PCV** on the page of the **Mode** setting, after "AutoSet for Her". Once chosen,
  the Mode row reads "PCV". Mode PAC stays a mode of its own.
- Inside the machine PCV is **Mode PAC plus a stored flag**. Choosing PCV stores Mode = PAC and the
  flag; choosing any other mode clears the flag. The firmware never gets a Mode value it does not
  know. For the same reason everything that leaves the machine (data card, reports, modem) describes
  the night as Mode PAC.
- In PCV the pressure wave of Mode PAC is replaced: the pressure alternates between the **EPAP**
  setting and the **IPAP** setting, a breath every period of the **Resp. Rate** setting, staying
  at IPAP for the **Ti** setting. The change of pressure is smoothed as in `breath.c`. The patient
  does not start or end breaths.
- A new row **Target Vt** (Off, 50 to 1000 ml), shown only in PCV, adds **closed-loop volume
  control**. With a target set, the high pressure is no longer fixed: it is adjusted to hold the
  tidal volume, between EPAP + 2 cmH₂O and the IPAP setting, which becomes the ceiling. The patient
  can then start breaths (Trigger setting) and the Resp. Rate setting is the backup rate. The
  adjustment is made by the factory code of Mode iVAPS, which the patch calls.
- Target Vt is edited like the factory EPR Level row: pressing the dial on the row starts the edit,
  turning the dial changes the value, pressing again stores it.
- The **Rise Time** row of Mode PAC has no effect in PCV and is hidden there. In Mode PAC, and in
  every other mode that has it, it is shown as before.
- Every other mode, Mode PAC included, is unchanged in menu and in therapy: the injected therapy
  routine first calls the factory routine it replaced and, when PCV is not chosen, does nothing
  else.

The Settings list in Mode PCV, from the top: Therapy (heading), Mode (PCV), IPAP, EPAP, Resp. Rate,
Ti, Trigger, **Target Vt**, Mask, Comfort (heading), and the rest of the list exactly as in Mode
PAC.

**Where things come from.** Read this before relying on the therapy:

| Part | Source |
|---|---|
| Two-state timer (high / low pressure), smoothing of the pressure change | `breath.c` of AirBreak (`ref/airbreak_breath.c`), rewritten for the pressure path of the two-level modes |
| The four settings that drive it | The factory rows of Mode PAC (IPAP, EPAP, Resp. Rate, Ti) instead of the AutoSet rows that `breath.c` borrowed |
| Volume measurement | The factory ventilation estimator of Mode iVAPS (`0x080A41C0`), called with a dead space of 0 |
| Volume control law, its gains and its limits of speed | The factory servo of Mode iVAPS (`0x080ABB4C`), unchanged |
| PCV as an entry of the Mode page that is stored as Mode PAC plus a flag | This patch's own design |
| What the target means (a volume per breath, held at the actual rate), the floor of EPAP + 2, IPAP as ceiling, patient-started breaths with a backup rate | This patch's own design, after how pressure-controlled modes with a volume target are described for ventilators (section 5.3) |
| Every other number (section 5.4) | This patch's own choice |

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are two variants of the same patch, for two input images (ASV line only):

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | base → base + this patch (`…-0401-PCV.bin`) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` → `1c483fa92f885abe2ae23c2c70806f1ac638677b` |
| `from_v25/` | v25 → **v26** (`…_v26_…_AutoLight_KPAP.bin`: the name of v25 with the version changed; a longer name would pass the path limit of Windows) | `a1e56dd43f89b3ab873e5b18b42599934f555502` → `c1cf98dacaf0cb75853a4736da771d2ffbacdc32` |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. The v25 image is the output
of the *APAP Lowenstein* package (`from_v23h/`), in its build with the softPAP level 3 ceiling of
21 cmH₂O. This file describes the base variant; section 12
lists what differs in the other.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 12 regions (2172 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/pcv_code.bin` | 1744 bytes of code and four tables injected at `0x0803EA10` |
| `payload/pcv.lst`, `payload/pcv.sym` | Disassembly and symbol map of the payload |
| `src/pcv.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_pcv.py`, `tools/sram_after_start_pac.bin` | Runs the injected therapy routine of an image in Unicorn, with the factory iVAPS routines of the same image and a simulated lung (section 9.1). The second file is a copy of the machine's RAM taken in the emulator after start-up |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 9.3) |
| `ref/airbreak_breath.c`, `ref/airbreak_state.h` | The original PCV of AirBreak, for comparison |
| `screens/` | Emulator screenshots referred to in section 9.2 |
| `from_v25/` | The other variant: `patch.json`, `apply_patch.py`, `payload/` (section 12) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1, checks that every patched site holds the expected
bytes, writes the new bytes, recomputes the block checksums and checks the SHA-1 of the result. If
anything does not match, nothing is written. For the v25 image use the `apply_patch.py` inside
`from_v25/`.

## 3. Background

### 3.1 The PCV of AirBreak

`breath.c` is 102 lines. AirBreak compiled it and wrote it over the factory routine at
`0x080BB734` (their `Makefile`: `breath-offset := 0x80bb734`). What it does on every pass:

- returns at once when no therapy is running (therapy integer variable `0x6F` is 0);
- sets the float variable `0x0D` to 30.0 (in their words the maximum pressure difference);
- keeps a small state block at `0x20001F00`: the current state (high or low), the time of the last
  change, and optional overrides for the two pressures and the two times;
- the **high** pressure is float variable `0x09` and the **low** pressure is 4.0; the time in each
  state is float variable `0x0A` × 250 ms. Variables `0x09` and `0x0A` are the Max Pressure and
  Min Pressure settings of Mode AutoSet: the instruction of the project was to put the machine in
  AutoSet and use those two rows as pressure and timing;
- when the time of the current state is over, changes state;
- the commanded pressure moves towards the pressure of the state through a 3 : 1 filter,
  `new = (3 × old + target) / 4`, written to float variable `0x2D`.

Their documentation lists as a feature a "Pressure Control Ventilator (PCV) mode that oscillates
between high and low pressure at a configurable breathing rate" and, under development and never
written, "Closed loop air volume control with backup respiration rates".

In the images of this folder the routine at `0x080BB734` is the factory one; `breath.c` was never
applied to them. It is the step of the module that applies the pressure ramp (it is reached only
through the method table at `0x080F96D0`), and it runs about 50 times per second in every mode
(288 passes in 5.8 s of therapy in the emulator). This patch does not touch it.

### 3.2 The therapy variables and the pressure path of the two-level modes

The Mode setting is the option variable `0x020D`. Its twelve values are 0 CPAP, 1 AutoSet,
2 APAP, 3 S, 4 ST, 5 T, 6 VAuto, 7 ASV, 8 ASVAuto, 9 iVAPS, 10 PAC, 11 AutoSet for Her.

The therapy keeps its working values in two arrays: integer variables at `0x2000E750 + 4 × n` and
float variables `0x7E` words above, at `0x2000E948 + 4 × n`. The factory code reaches them through
two small getters, `0x080A0840` (integer) and `0x080A082A` (float). Pressures are in cmH₂O.

The variables that matter here. Their meaning comes from the annotations of airbreak-plus for this
firmware (`patches/common_code.h`) and from the factory routines quoted in this file; the values in
the last column were read in the emulator, in Mode PAC with the default settings:

| Variable | Meaning | Value read |
|---|---|---|
| ivar `0x00` | therapy clock, 10 ms per count | |
| ivar `0x02` | breath period of the Resp. Rate setting, 10 ms | 600 (10 / min) |
| ivar `0x05` | Ti setting, 10 ms | 200 (2.0 s) |
| fvar `0x07` | Trigger setting, as a flow in L/min | 4.8 (Med) |
| fvar `0x0D` | highest pressure the final command may reach | 30.0 |
| fvar `0x0E`, `0x0F` | IPAP and EPAP settings | 10.0, 4.0 |
| fvar `0x20` | progress of the breath: below 0.5 inspiration, from 0.5 expiration | |
| fvar `0x25` | patient flow, leak compensated, L/min | |
| fvar `0x28` | commanded low pressure (EPAP) | |
| fvar `0x29` | commanded pressure above it (the pressure support of the moment) | |
| fvar `0x2D` | low pressure after the ramp | |
| fvar `0x2A` | final pressure command | |

The therapy is made of modules. Each has an object in RAM and a method table of seven words in
flash, `[enter, 0, 0, method, method, method, step]`; 132 such tables lie between `0x080F8000` and
`0x080FA000`. The steps of the active modules run one after the other, each at its own rate (the
wave step below 100 times per second, the ramp step 50).

**The module that makes the two-level pressure wave** has its table at `0x080F9760`:

```
080F9760  2d 03 0b 08 00 00 00 00 00 00 00 00 39 03 0b 08 49 03 0b 08 9d 03 0b 08 a5 03 0b 08
```

Its step (last word, at `0x080F9778`) is `0x080B03A4`. In the emulator it ran 577 times in 5.8 s of
therapy in Mode PAC and never in Mode iVAPS or Mode CPAP. It is a small state machine on the breath
progress (fvar `0x20`) that writes the commanded low pressure (fvar `0x28`, from the EPAP setting)
and the commanded pressure above it (fvar `0x29`: rising to IPAP − EPAP during inspiration, falling
back during expiration). **This pointer is the one therapy hook of the patch.**

**The final pressure command** is computed afterwards by `0x080BC992`, which also ran 577 times in
every mode tried:

```
080BC99A  29 21        movs    r1, #0x29
080BC99C  04 a8        add     r0, sp, #0x10
080BC99E  e3 f7 44 ff  bl      #0x80a082a            fvar 0x29: pressure above the low pressure
080BC9A2  2d 21        movs    r1, #0x2d
080BC9A4  03 a8        add     r0, sp, #0xc
080BC9A6  e3 f7 40 ff  bl      #0x80a082a            fvar 0x2D: low pressure after the ramp
080BC9AA  0d 21        movs    r1, #0xd
080BC9AC  02 a8        add     r0, sp, #8
080BC9AE  e3 f7 3c ff  bl      #0x80a082a            fvar 0x0D: the limit
080BC9B2  03 98        ldr     r0, [sp, #0xc]
080BC9B4  90 ed 00 0a  vldr    s0, [r0]
080BC9B8  04 98        ldr     r0, [sp, #0x10]
080BC9BA  d0 ed 00 0a  vldr    s1, [r0]
080BC9BE  02 98        ldr     r0, [sp, #8]
080BC9C0  30 ee 20 8a  vadd.f32 s16, s0, s1          sum
080BC9C4  90 ed 00 0a  vldr    s0, [r0]
080BC9C8  b4 ee 48 0a  vcmp.f32 s0, s16
080BC9CC  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080BC9D0  48 bf        it      mi
080BC9D2  b0 ee 40 8a  vmovmi.f32 s16, s0            the smaller of the sum and the limit
080BC9D6  2a 21        movs    r1, #0x2a
080BC9D8  01 a8        add     r0, sp, #4
080BC9DA  e3 f7 26 ff  bl      #0x80a082a
080BC9DE  34 21        movs    r1, #0x34
080BC9E0  00 a8        add     r0, sp, #0
080BC9E2  e3 f7 22 ff  bl      #0x80a082a            fvar 0x34: a correction of the blower control
080BC9E6  00 98        ldr     r0, [sp]
080BC9E8  90 ed 00 0a  vldr    s0, [r0]
080BC9EC  01 98        ldr     r0, [sp, #4]
080BC9EE  38 ee 00 0a  vadd.f32 s0, s16, s0
080BC9F2  05 b0        add     sp, #0x14
080BC9F4  80 ed 00 0a  vstr    s0, [r0]              fvar 0x2A = min(fvar 0x2D + fvar 0x29, fvar 0x0D) + fvar 0x34
080BC9F8  bd ec 02 8b  vpop    {d8}
080BC9FC  00 bd        pop     {pc}
```

So in a two-level mode the pressure is `EPAP after the ramp + fvar 0x29`, limited to fvar `0x0D`
(30.0 in these images; `breath.c` wrote the same 30.0 there on every pass). A routine that runs in
the place of the wave step and writes fvar `0x28` and fvar `0x29` therefore decides the pressure,
and the ramp, the limit and the blower control stay the factory ones. airbreak-plus uses the same
point for its own experiment (`patches/squarewave.c`).

### 3.3 The volume engine of Mode iVAPS

Mode iVAPS holds a target ventilation by moving the pressure support. Two factory modules do it.
In the emulator both steps ran in Mode iVAPS only.

**The ventilation estimator**: table `0x080F91E4`, object at `0x200130C0`, enter `0x080A4048`,
step `0x080A41C0`. On every pass it takes half the absolute value of the patient flow (the average
of that over a minute is the minute ventilation, in L/min) and passes it through filters kept in
the object: a slow one (offset `0x10`, result in fvar `0xB2`) and a fast one (offset `0xC0`, fvar
`0xB1`). With the target ventilation T (fvar `0x18`) it writes the two relative errors
fvar `0xB4` = (slow − T) / T and fvar `0xB5` = (fast − T) / T.

Before the filters it removes the **dead space**, which is what makes the iVAPS figure an alveolar
ventilation. On entering the mode it computes a threshold from fvar `0x1D` (the dead space of the
patient; where the firmware gets that value from was not traced here) and stores it in the object:

```
080A406E  0a 98        ldr     r0, [sp, #0x28]
080A4070  df ed 4e 0a  vldr    s1, [pc, #0x138]
080A4074  90 ed 00 0a  vldr    s0, [r0]
080A4078  20 ee 20 0a  vmul.f32 s0, s0, s1
080A407C  df ed 4c 0a  vldr    s1, [pc, #0x130]
080A4080  20 ee 20 0a  vmul.f32 s0, s0, s1
080A4084  df ed 4d 0a  vldr    s1, [pc, #0x134]      × 100 × 60 / 1000
080A4088  80 ee 20 0a  vdiv.f32 s0, s0, s1
080A408C  84 ed 60 0a  vstr    s0, [r4, #0x180]      [object + 0x180] = dead-space threshold
```

and on every pass:

```
080A4270  94 f8 84 01  ldrb.w  r0, [r4, #0x184]      [object + 0x184]: sign of the flow on the previous pass
080A4274  b5 ee 40 9a  vcmp.f32 s18, #0
080A4278  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080A427C  04 d5        bpl     #0x80a4288
080A427E  48 b1        cbz     r0, #0x80a4294
080A4280  00 20        movs    r0, #0
080A4282  c4 f8 88 01  str.w   r0, [r4, #0x188]      the flow became negative: clear the counter
080A4286  03 e0        b       #0x80a4290
080A4288  20 b9        cbnz    r0, #0x80a4294
080A428A  c4 f8 88 01  str.w   r0, [r4, #0x188]      the flow became positive: clear the counter
080A428E  01 20        movs    r0, #1
080A4290  84 f8 84 01  strb.w  r0, [r4, #0x184]
080A4294  94 ed 62 0a  vldr    s0, [r4, #0x188]
080A4298  30 ee 08 0a  vadd.f32 s0, s0, s16          counter += |flow| of this pass
080A429C  84 ed 62 0a  vstr    s0, [r4, #0x188]
080A42A0  d4 ed 60 0a  vldr    s1, [r4, #0x180]      the threshold
080A42A4  00 98        ldr     r0, [sp]
080A42A6  b4 ee 60 0a  vcmp.f32 s0, s1
080A42AA  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080A42AE  ae bf        itee    ge
080A42B0  c0 ed 00 8a  vstrge  s17, [r0]             counter at or above the threshold: fvar 0xB0 = half |flow|
080A42B4  00 21        movlt   r1, #0
080A42B6  01 60        strlt   r1, [r0]              below it (still moving the dead space): fvar 0xB0 = 0
```

Fvar `0xB0` is what goes into the two filters. With the threshold at 0 every pass counts, and the
estimator measures the **total** ventilation:
tidal volume × rate. This is the one thing the patch changes in what the estimator sees, and it
changes it by writing 0 to the object before calling the step, not by changing the routine.

**The servo**: table `0x080F9688`, object at `0x20017804`, step `0x080ABB4C`. It integrates the
pressure support above the lowest one (fvar `0xAC`) from the two errors:

```
080ABC16  02 98        ldr     r0, [sp, #8]
080ABC18  fe ee 00 1a  vmov.f32 s3, #-5.000000e-01   -0.5
080ABC1C  90 ed 00 0a  vldr    s0, [r0]              fast error (fvar 0xB5)
080ABC20  01 98        ldr     r0, [sp, #4]
080ABC22  df ed 51 0a  vldr    s1, [pc, #0x144]      literal -0.7
080ABC26  90 ed 00 1a  vldr    s2, [r0]              slow error (fvar 0xB4)
080ABC2A  b4 ee 61 0a  vcmp.f32 s0, s3
080ABC2E  60 ee 20 0a  vmul.f32 s1, s0, s1           s1 = -0.7 × fast error
080ABC32  21 ee 21 1a  vmul.f32 s2, s2, s3           s2 = -0.5 × slow error
080ABC36  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080ABC3A  17 d4        bmi     #0x80abc6c            fast error below -0.5: use s1
080ABC3C  df ed 4b 1a  vldr    s3, [pc, #0x12c]      literal -0.3
080ABC40  b4 ee 61 0a  vcmp.f32 s0, s3
080ABC44  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080ABC48  a8 bf        it      ge
080ABC4A  f0 ee 41 0a  vmovge.f32 s1, s2             fast error at or above -0.3: use s2
080ABC4E  0d da        bge     #0x80abc6c
080ABC50  df ed 47 1a  vldr    s3, [pc, #0x11c]      literal 0.3
080ABC54  70 ee c1 0a  vsub.f32 s1, s1, s2
080ABC58  30 ee 21 0a  vadd.f32 s0, s0, s3
080ABC5C  20 ee 80 0a  vmul.f32 s0, s1, s0
080ABC60  df ed 44 0a  vldr    s1, [pc, #0x110]      literal 0.2
080ABC64  80 ee 20 0a  vdiv.f32 s0, s0, s1
080ABC68  71 ee 40 0a  vsub.f32 s1, s2, s0           between the two: blend from s2 to s1
080ABC6C  20 ee 88 0a  vmul.f32 s0, s1, s16          × the factor computed before (see below)
080ABC70  03 98        ldr     r0, [sp, #0xc]
080ABC72  df ed 41 0a  vldr    s1, [pc, #0x104]      literal 100
080ABC76  80 ee 20 0a  vdiv.f32 s0, s0, s1
080ABC7A  d0 ed 00 0a  vldr    s1, [r0]
080ABC7E  30 ee 20 8a  vadd.f32 s16, s0, s1          support = support + rate / 100
080ABC82  b5 ee 40 8a  vcmp.f32 s16, #0
080ABC86  f1 ee 10 fa  vmrs    apsr_nzcv, fpscr
080ABC8A  48 bf        it      mi
080ABC8C  9f ed 3b 8a  vldrmi  s16, [pc, #0xec]      never below 0
```

The rate is in cmH₂O per second for a relative error of 1 (the step runs 100 times per second, hence
the division by 100): −0.5 × the slow error normally, −0.7 × the fast error when the fast filter
shows the ventilation more than half below the target. The factor in front (fvar `0xAD`, computed at
`0x080ABB86`–`0x080ABBE4` from fvar `0xAE`) is 1 while that input is below the target, falls
linearly to 0 at twice the target, and stops the support from growing further when the ventilation
is already well above target. After the lines above the routine limits the support to
`[object + 0x0C]`, the room between the lowest and the highest pressure support (fvars `0x1C` and
`0x1B`), and writes 0 when the ramp state (ivar `0x1B`) is 0 or the hold flag (ivar `0x76`) is 1.

Both steps work on their own objects, which the factory builds at start-up in every mode. The servo
step reads no mode variable. The estimator step reads one (ivar `0x12`), and only to choose what it
copies into fvar `0xB3`, a variable the servo does not read. They can therefore be called from
another module. Section 9.1 runs exactly that, with the instructions of the image.

### 3.4 The clinical Settings list: three call sites

The clinical Settings list is built once, with all its rows; which rows are shown is decided
afterwards by the visibility of the variable each row is bound to. The three places of interest
(r4 is the list; `0x08065D54` creates the row of an option variable, `0x08064E8C` is
`scrollbar_add_item`):

```
08062052  00 21        movs    r1, #0
08062054  40 f2 0d 20  movw    r0, #0x20d            variable 0x20D: Mode
08062058  03 f0 7c fe  bl      #0x8065d54            creates the Mode row
0806205C  01 00        movs    r1, r0
0806205E  20 00        movs    r0, r4
08062060  02 f0 14 ff  bl      #0x8064e8c            appends it
```

```
080623C8  01 23        movs    r3, #1
080623CA  40 f2 db 12  movw    r2, #0x1db
080623CE  01 00        movs    r1, r0
080623D0  38 00        movs    r0, r7
080623D2  03 f0 c0 ff  bl      #0x8066356            the Rise Time row: its own class, table 0x080F2B1C, variables 0x218 and 0x1DB
080623D6  00 e0        b       #0x80623da
080623D8  00 20        movs    r0, #0
080623DA  01 00        movs    r1, r0
080623DC  20 00        movs    r0, r4
080623DE  02 f0 55 fd  bl      #0x8064e8c            appends it
```

```
08062406  00 21        movs    r1, #0
08062408  40 f2 13 20  movw    r0, #0x213
0806240C  03 f0 a2 fc  bl      #0x8065d54            the row of variable 0x213: Mask
08062410  01 00        movs    r1, r0
08062412  20 00        movs    r0, r4
08062414  9c f0 08 ff  bl      #0x80ff228            airbreak-plus hook that appends it
```

The calls at `0x08062058`, `0x080623DE` and `0x08062414` are the three the patch redirects: the
first to give the Mode row its extra option, the second to give the Rise Time row its own rule of
visibility, the third to put a new row in front of Mask. The first two are untouched in every image
of this folder. The third already goes to a hook of the base image (in v25 to a hook of a later
package); the patch keeps that target and jumps to it after adding its own row (section 12).

The list is created with room for a fixed number of rows:

```
08061FB8  01 23        movs    r3, #1
08061FBA  4f 22        movs    r2, #0x4f             79 rows
```

### 3.5 The two row classes, the option page, and window memory

The firmware has two classes for a row bound to a variable:

| Class | Method table | Created by | How it is edited | Window memory per row |
|---|---|---|---|---|
| Row with a page | `0x080F3714` | `0x08065D54` in these images (Mode, Mask, …) | pressing the dial opens a page with a heading and one row per option | 52 bytes for the row and 52 for each row of the page |
| Row edited in place | `0x080F2BB8` | `0x0806645C` (the factory **EPR Level** row) | pressing the dial starts the edit on the row itself, turning it changes the value, pressing again stores it | 52 bytes |

The display library has a fixed block of 36500 bytes for its windows, and every row of every list
and page takes part of it for as long as the firmware runs. Free bytes after start-up: 5696 in the
base image, 340 in v25.

**The row edited in place** is used for Target Vt. Its constructor (the object is `0x1C` bytes;
offset `0x0A` holds the id of the variable, offset `0x10` the flag byte, offset `0x18` the value
being edited):

```
0806645C  10 b5        push    {r4, lr}
0806645E  04 46        mov     r4, r0
08066460  ff f7 09 ff  bl      #0x8066276            base constructor: keeps the variable id (r1) and the units flag (r2)
08066464  07 48        ldr     r0, [pc, #0x1c]       literal 0x080F2BB0
08066466  00 f1 08 01  add.w   r1, r0, #8
0806646A  21 60        str     r1, [r4]              method table = 0x080F2BB8
0806646C  8c 30        adds    r0, #0x8c
0806646E  60 61        str     r0, [r4, #0x14]
08066470  01 20        movs    r0, #1
08066472  a0 61        str     r0, [r4, #0x18]
08066474  20 46        mov     r0, r4
08066476  10 bd        pop     {r4, pc}
```

It serves numeric variables as well as option variables: the value is stepped and stored through
the variable's own descriptor. The table has 31 entries (two zero words in front of it belong to the
object layout):

```
080F2BB0  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
080F2BC0  89 d3 06 08 37 d4 06 08 05 e6 06 08 81 d3 06 08
080F2BD0  f5 62 06 08 00 00 00 00 00 00 00 00 01 63 06 08
080F2BE0  87 d3 06 08 c3 e4 06 08 c9 e4 06 08 01 e5 06 08
080F2BF0  0b e5 06 08 c7 d5 06 08 9d 62 06 08 43 d5 06 08
080F2C00  bb 62 06 08 d9 62 06 08 c3 e5 06 08 99 64 06 08
080F2C10  85 e5 06 08 21 e6 06 08 89 e6 06 08 01 65 06 08
080F2C20  5d e7 06 08 2d 63 06 08 89 64 06 08 ab 64 06 08
080F2C30  b7 64 06 08
```

| Entry | Factory routine | What it does |
|---|---|---|
| 12 | `0x0806E4C8` | copies the visibility of the variable into bit 4 of the flag byte; returns 1 if the bit changed |
| 25 | `0x08066500` | writes the text of the value being shown or edited into a buffer |
| 27 | `0x0806632C` | the dial was pressed again: stores the value (entry 29) and leaves the edit |
| 29 | `0x080664AA` | `variable_set_by_id(variable of the row, value being edited)` |

A list is refreshed by `0x0806510C`, which calls entry 12 of **every** item and rearranges the list
when any of them reports a change. A row therefore appears or disappears by itself when entry 12
answers differently. The patch uses this for Target Vt and for Rise Time (section 4).

The Rise Time row is of a third class (table `0x080F2B1C`, constructor `0x08066356`), a row edited in
place over two variables. Its entry 12 is `0x08066376`.

**The row with a page** is the Mode row. It is made of three objects:

- the row (`0x18` bytes, table `0x080F3714`), whose offset `0x14` points to
- the page (`0x2C` bytes, constructor `0x0806E93C`), whose offset `0x0C` points to
- the **option set** (`0x2C` bytes, constructor `0x08065818`, table `0x080F567C`). At its offset 4 it
  holds an accessor of the variable, and the accessor keeps the option being shown in the byte at its
  offset `0x15` (offset `0x19` of the option set).

The table of the option set (two zero words, then 13 entries):

```
080F5674  00 00 00 00 00 00 00 00 6f 58 06 08 75 58 06 08
080F5684  7b 58 06 08 81 58 06 08 8d 58 06 08 93 58 06 08
080F5694  99 58 06 08 9f 58 06 08 a5 58 06 08 ad 58 06 08
080F56A4  b3 58 06 08 b7 58 06 08 bb 58 06 08 00 00 00 00
```

| Entry | Routine | What it does |
|---|---|---|
| 0, 1 | `0x0806586E`, `0x08065874` | next / previous allowed option becomes the option shown |
| 2 | `0x0806587A` → `0x0806A4E6` | **load**: option shown ← stored value of the variable |
| 3 | `0x08065880` → `0x0806AE3A` | **store**: stored value ← option shown |
| 9 | `0x080658AC` | returns the option shown |
| 10, 11 | `0x080658B2`, `0x080658B6` | first / last allowed option |

The page talks to the variable only through this table, always by indirect call. Counted in the
emulator on the Mode page: opening the page ran entry 2 once and entry 9 four times; three steps
of the dial ran entry 0 three times; pressing the dial on an option ran entry 3 once.

The page creates one row per allowed option, up to the last allowed one:

```
0806E99E  00 f0 6b f8  bl      #0x806ea78            entry 11 of the option set: last allowed option
0806E9A2  b0 42        cmp     r0, r6
0806E9A4  14 db        blt     #0x806e9d0            past it: done
0806E9A6  31 46        mov     r1, r6
0806E9A8  28 46        mov     r0, r5
0806E9AA  f6 f7 93 ff  bl      #0x80658d4            is option r6 allowed?
0806E9AE  00 28        cmp     r0, #0
0806E9B0  f0 d0        beq     #0x806e994            no: no row for it
```

and an option is allowed only if its index is below the number of options of the variable's
descriptor (the end of the test `0x0806A894`):

```
0806A97C  20 7d        ldrb    r0, [r4, #0x14]
0806A97E  14 21        movs    r1, #0x14
0806A980  a4 4a        ldr     r2, [pc, #0x290]
0806A982  12 68        ldr     r2, [r2]
0806A984  01 fb 00 20  mla     r0, r1, r0, r2
0806A988  40 7a        ldrb    r0, [r0, #9]          number of options of the descriptor
0806A98A  ed b2        uxtb    r5, r5
0806A98C  85 42        cmp     r5, r0
0806A98E  04 d2        bhs     #0x806a99a            index at or above it: not allowed
0806A990  f6 b2        uxtb    r6, r6
0806A992  00 2e        cmp     r6, #0
0806A994  01 d0        beq     #0x806a99a
0806A996  01 20        movs    r0, #1                allowed
0806A998  00 e0        b       #0x806a99c
0806A99A  00 20        movs    r0, #0
```

The text of option n is the string "first option string of the descriptor + n". So a 13th row
appears on the page only if the descriptor says 13 options and has 13 consecutive option strings.

The text shown on the Mode row in the list does **not** come from the option set. Entry 25 of the
row builds a temporary accessor of the variable and takes the text of its stored value:

```
0806E736  30 b5        push    {r4, r5, lr}
0806E738  0c 46        mov     r4, r1
0806E73A  b0 f9 0a 10  ldrsh.w r1, [r0, #0xa]        id of the variable of the row
0806E73E  8f b0        sub     sp, #0x3c
0806E740  15 46        mov     r5, r2
0806E742  00 f0 2f f8  bl      #0x806e7a4
0806E746  f8 f7 0d fa  bl      #0x8066b64            a temporary accessor of that variable
0806E74A  2a 46        mov     r2, r5
0806E74C  21 46        mov     r1, r4
0806E74E  00 a8        add     r0, sp, #0
0806E750  f8 f7 1b fa  bl      #0x8066b8a            the text of its value
0806E754  ff f7 32 ff  bl      #0x806e5bc
0806E758  0f b0        add     sp, #0x3c
0806E75A  30 bd        pop     {r4, r5, pc}
```

### 3.6 Which rows are shown in which mode

For the rows it adds, the base image has a registry of 8-byte records in the code block: container,
kind (1 = numeric), variable id, and a 32-bit mask of the Mode values in which the variable is
visible. Container `0x7F` means that the record only sets the visibility (the row itself is created
elsewhere). The registry ends at the first erased record:

```
080637BE  02 01 9a 00 ff 0f 00 00
080637C6  ff ff ff ff ff ff ff ff
080637CE  ff ff ff ff ff ff ff ff
```

`0x080637BE` is its last record in the base image and `0x080637C6` the terminator.

### 3.7 Strings

Each string id has an 8-byte record in the string directory at `0x08004260` (maximum length, then
a pointer to an array with one 16-bit index per language); the index selects an entry of the raw
table of text pointers, whose base is `0x0801FAD0`. The routine that returns the text of an id
(`0x0806D0CA`) checks neither number against the size of a table. A record placed anywhere above
the directory therefore has a valid id, `(address − 0x08004260) / 8`, and a pointer slot placed
anywhere above the raw table has a valid index, `(address − 0x0801FAD0) / 4`, as long as both
numbers stay positive 16-bit values. The patch uses this to add strings in erased flash without
moving the directory or the raw table (the *APAP Lowenstein* package of this folder does the same
and shows the routine).

Factory strings used as they are: 318 "Off", 319 "On", 152 "ml".

### 3.8 The variables

RDH (`0x01F4`) and RDW (`0x01F5`) are numeric variables of the factory Reminders feature, which
airbreak-plus removes; the base image leaves them unused, with an empty name, and no package of
this folder up to v25 uses them. They are stored settings (they keep their value with the power
off). Their 28-byte descriptors before the patch:

```
0800825C  87 00 00 00 08 01 de 00 00 00 00 00 04 61 00 00 00 00 00 00 00 00 01 00 07 00 de 00
08008278  87 00 00 00 08 01 de 00 00 00 00 00 04 61 00 00 00 00 00 00 00 00 01 00 07 00 de 00
```

Offset 0 is a flag word, offset 6 the name string (222, an empty string), offset 8 the default
value (0), offset `0x0C` the highest value, offset `0x10` the lowest, offset `0x16` the scale,
offset `0x18` the step and offset `0x1A` the unit string. The default is 0, so a machine that
already ran one of these images has 0 stored in both: no PCV flag and Target Vt Off.

The Mode setting is the option variable MOP (`0x020D`). Its 20-byte descriptor before the patch:

```
08008584  07 00 0b 00 73 01 0c 00 07 0c 00 00 ff ff 00 00 f1 00 00 00
```

Offset 6 is the name string (12, "Mode"), offset 8 the default value (7, ASV), offset 9 the number
of options (12), offset `0x0C` the mask of allowed options (`0x0000FFFF`), offset `0x10` the string
of the first option (241; option n has the string 241 + n).

## 4. What the patched firmware does

**Menu.**

- The Mode page has 13 options. "PCV" is the last one, after "AutoSet for Her".
- Choosing PCV stores Mode = PAC and the flag (RDW = 1). The Mode row then reads "PCV", and the
  list shows the rows of Mode PAC with *Target Vt* in front of Mask.
- Opening the Mode page while in PCV shows PCV as the current option.
- Choosing any other option stores that mode and clears the flag. Choosing PAC while in PCV leaves
  Mode = PAC without the flag: plain Mode PAC.
- *Target Vt* is created in front of the Mask row. It is shown only in PCV. It shows Off for 0 and
  otherwise the volume followed by "ml" (50 to 1000 in steps of 50).
- The Rise Time row is hidden in PCV and shown again when another mode is chosen.
- If the flag is found set while Mode is not PAC (Mode changed by something other than this page),
  it is cleared when the list is refreshed. If Mode were ever found stored as 12, it is put right
  (Mode = PAC, flag = 1) the next time the Mode row loads its value.
- Nothing else in the list changes. In particular, in PCV the list from the Comfort heading down is
  the list of Mode PAC, because Mode *is* PAC.

**Therapy**, in PCV, on every pass of the two-level wave module (100 per second):

1. The factory step runs, so that its own state stays current.
2. A two-state timer on the therapy clock decides between high and low: high lasts Ti; low lasts
   until the period of the Resp. Rate setting is over.
3. Without a volume target the height of the high state is IPAP − EPAP.
4. The commanded pressure above EPAP follows the state through a first-order filter with a time
   constant of 70 ms. The commanded low pressure is the EPAP setting.
5. With a volume target (section 5.2) the height of the high state comes from the iVAPS servo, and
   the low state also ends when the patient starts to breathe in.

The Rise Time setting has no effect in PCV (the pressure change is the 70 ms filter), which is why
its row is hidden there. The Trigger row stays; it is used only with a volume target.

When PCV is not chosen the routine calls the factory step and returns; if PCV had been on, it
first clears the variables it had borrowed (section 7.6).

## 5. The rules, and the origin of each number

### 5.1 The pressure wave

```
ti      = Ti setting (ivar 0x05), at least 0.30 s
period  = period of the Resp. Rate setting (ivar 0x02), at least ti + 0.50 s
high:   after ti                      -> low
low:    after period - ti             -> high          (machine breath)
ps      = 0.866 x ps + 0.134 x (high ? top : 0)        each pass of 10 ms
commanded low pressure (fvar 0x28)   = EPAP setting
commanded pressure above (fvar 0x29) = ps
```

`top` is IPAP − EPAP without a volume target.

The filter is the one of `breath.c`. There it is `new = (3 × old + target) / 4` in a routine that
runs every 20 ms, which is a time constant of 20 ms / ln(4 / 3) = 70 ms. The wave step runs every
10 ms, and the same time constant there is a factor of exp(−10 / 69.5) = 0.866 per pass. The
pressure covers 63 % of a change in 70 ms and 95 % in about 210 ms.

What was not carried over from `breath.c`: the ±0.01 added on alternate passes (it only kept the
on-screen graph of the original moving), the state block at `0x20001F00` with its overrides, and
the write of 30.0 to fvar `0x0D` (these images already hold 30.0 there).

### 5.2 The volume loop

With Target Vt above 0:

```
floor   = min(2.0, IPAP - EPAP)
avg     = running mean of the last breath periods (new = old + (period of the last breath - old) / 4)
target  = Target Vt x 6 / avg        L/min: ml per breath x breaths per minute / 1000, avg in 10 ms
fvar 0x18 = target ; fvar 0x1C = floor ; fvar 0x1B = IPAP - EPAP
[estimator + 0x180] = 0              dead space 0: total ventilation
[servo + 0x0C]      = IPAP - EPAP - floor
estimator step (0x080A41C0) ; servo step (0x080ABB4C)
top     = min(floor + fvar 0xAC, IPAP - EPAP)
```

and in the low state a breath also starts when the patient flow (fvar `0x25`) is above the Trigger
setting (fvar `0x07`), once 0.60 s have passed since the end of the last inspiration.

On the first pass with a target the loop is started as the factory starts Mode iVAPS: the three
filters of the estimator are set to the target with the factory routines `0x080BF1A0` and
`0x080BDC42`, the errors and the servo output are cleared. The pressure therefore starts at
EPAP + 2 and climbs.

The target of the servo is a ventilation. It is computed from the volume per breath and the
**actual** rate, so that what is held is the volume of each breath: if the patient breathes faster
than the backup rate, the target ventilation rises with the rate and each breath still aims at
Target Vt.

### 5.3 Why this shape

Ventilators with a pressure-controlled mode and a volume target (the documents read for this call
them PRVC, VC+, AutoFlow, APV, PCV-VG) keep the breath pressure-controlled and time-cycled and move
only the inspiratory pressure, from one breath to the next, to reach a tidal volume; the pressure
has a floor a little above PEEP and a ceiling set by the user, and when the ceiling is reached the
volume is simply not delivered. Breaths started by the patient get the same pressure and the same
inspiratory time; the set rate is the backup. The patch follows that description with the pieces
the firmware already has: the iVAPS estimator and servo give the adjustment, the IPAP row is the
ceiling, EPAP + 2 the floor. It is slower than those ventilators: the factory servo moves the
pressure by 0.5 to 0.7 cmH₂O per second for a ventilation 100 % off target, where the
descriptions of PCV-VG allow up to 3 cmH₂O from one breath to the next.

### 5.4 Origin of each number and rule

| Number or rule | Origin |
|---|---|
| High / low pressure, two-state timer, filter 3 : 1 | `breath.c` |
| 0.866 per pass | The same time constant at 100 passes per second instead of 50 |
| High = IPAP, low = EPAP, time at high = Ti, period = Resp. Rate | This patch: the rows of Mode PAC, in place of AutoSet's Max Pressure, a fixed 4.0, and Min Pressure × 250 ms for both halves |
| Ti at least 0.30 s; expiration at least 0.50 s | This patch (guards against a setting that would leave no expiration) |
| Servo rates 0.5 and 0.7, thresholds −0.3 and −0.5, the reduction factor | Factory iVAPS servo, unchanged |
| Filters of the ventilation measurement | Factory iVAPS estimator, unchanged |
| Dead space 0 | This patch: the target is a tidal volume, not an alveolar one |
| Target = Target Vt × actual rate, mean of the period over about 4 breaths | This patch |
| Floor EPAP + 2 cmH₂O | This patch, after the PEEP + 2 of the PCV-VG descriptions |
| IPAP as ceiling | This patch, after the pressure limit of those modes |
| Patient breath above the Trigger setting, not before 0.60 s of expiration | This patch. The comparison with the Trigger flow is this patch's own, not the factory trigger of Mode PAC |
| Target Vt 50 to 1000 ml in steps of 50 | This patch |
| 30 s without a pass: start again | This patch |

## 6. Changes to the image

12 regions, 2172 bytes. The whole list (base variant):

| Address | Bytes | Region | Before | After |
|---|---|---|---|---|
| `0x0800825C` | 28 | `var_rdh_descriptor` | `870000000801de00000000000461000000000000000001000700de00` | `070000000801f67200000000e8030000000000000000010032009800` |
| `0x08008278` | 28 | `var_rdw_descriptor` | `870000000801de00000000000461000000000000000001000700de00` | `070000000801de00000000000100000000000000000001000100de00` |
| `0x0800858D` | 1 | `mode_option_count` | `0c` | `0d` |
| `0x08008594` | 2 | `mode_option_strings` | `f100` | `1473` |
| `0x0803DA10` | 344 | `new_strings` | `ff` × 344 | `section 6.3 / patch.json` |
| `0x0803EA10` | 1744 | `payload_code` | `ff` × 1744 | `payload/pcv_code.bin` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `50` |
| `0x08062058` | 4 | `hook_mode` | `03f07cfe` | `dcf7eefd` |
| `0x080623DE` | 4 | `hook_rise` | `02f055fd` | `dcf745fc` |
| `0x08062414` | 4 | `hook_mask` | `9cf008ff` | `dcf7f4fb` |
| `0x080637C6` | 8 | `menu_registry_record` | `ffffffffffffffff` | `7f01f40100040000` |
| `0x080F9778` | 4 | `step_wave` | `a5030b08` | `89ec0308` |

### 6.1 `0x0800825C`, `0x08008278` — the two variables

```
0800825C  07 00 00 00 08 01 f6 72 00 00 00 00 e8 03 00 00 00 00 00 00 00 00 01 00 32 00 98 00
08008278  07 00 00 00 08 01 de 00 00 00 00 00 01 00 00 00 00 00 00 00 00 00 01 00 01 00 de 00
```

RDH becomes *Target Vt*: name string 29430, default 0, range 0 to 1000 (`e8 03`), step 50
(`32 00`), unit string 152 ("ml"). RDW becomes the PCV flag: no name (222), default 0, range 0 to
1, step 1, no unit; it has no row. In both the flag word goes from `0x0087` to `0x0007`, the value of
the factory settings that Mode PAC shows in the list (IPAP, EPAP, Resp. Rate and Ti all have `0x0007`;
the meaning of bit 7 was not decoded).

### 6.2 `0x0800858D`, `0x08008594` — the Mode descriptor

```
08008584  07 00 0b 00 73 01 0c 00 07 0d 00 00 ff ff 00 00 14 73 00 00
```

The number of options goes from 12 to 13 (`0d`) and the string of the first option from 241 to
29460 (`14 73`). The mask of allowed options already had bit 12 set. With this the value 12 is one
the variable accepts; the Mode row never stores it (section 7.3).

### 6.3 `0x0803DA10` — new strings

Erased flash of the configuration block, above the strings of the *APAP Lowenstein* package. A
string id is (address of its record − `0x08004260`) / 8, and a pointer slot has the index
(address − `0x0801FAD0`) / 4 (section 3.7).

One record, id **29430** "Target Vt" (maximum length 10, pointer to its index array):

```
0803DA10  0a 00 00 00 20 da 03 08
```

Two index arrays, one 16-bit index per language (7 languages), for "Target Vt" and for "PCV":

```
0803DA20  dc 77 dd 77 de 77 dc 77 df 77 e0 77 e1 77 00 00
0803DA30  e2 77 e2 77 e2 77 e2 77 e2 77 e2 77 e2 77 00 00
```

into the pointer slots at `0x0803DA40` (indices 30684 and up):

```
0803DA40  80 da 03 08 8a da 03 08 93 da 03 08 9b da 03 08 a6 da 03 08 ae da 03 08 b6 da 03 08
```

and the texts from `0x0803DA80`:

| Language | 29430 | 29472 |
|---|---|---|
| English | Target Vt | PCV |
| French | VC cible | PCV |
| German | Ziel-Vt | PCV |
| Italian | Target Vt | PCV |
| Spanish | Vc deseado | PCV |
| Portuguese | Vc Pret | PCV |
| Dutch | Doel-Vt | PCV |

"Target Vt" follows the factory *Target Va* row of each language. Every character used already
appears in a factory text of the same language (the build checks it).

Thirteen consecutive records at `0x0803DB00`, ids **29460** to **29472**: the option strings of
Mode.

```
0803DB00  04 00 00 00 b0 4e 01 08
0803DB08  07 00 00 00 c0 4e 01 08
0803DB10  04 00 00 00 d0 4e 01 08
0803DB18  01 00 00 00 e0 4e 01 08
0803DB20  02 00 00 00 f0 4e 01 08
0803DB28  01 00 00 00 00 4f 01 08
0803DB30  05 00 00 00 10 4f 01 08
0803DB38  03 00 00 00 20 4f 01 08
0803DB40  07 00 00 00 30 4f 01 08
0803DB48  05 00 00 00 40 4f 01 08
0803DB50  04 00 00 00 50 4f 01 08
0803DB58  0f 00 00 00 60 4f 01 08
0803DB60  03 00 00 00 30 da 03 08
```

The first twelve are copies of the factory records 241 to 252:

```
080049E8  04 00 00 00 b0 4e 01 08
080049F0  07 00 00 00 c0 4e 01 08
080049F8  04 00 00 00 d0 4e 01 08
08004A00  01 00 00 00 e0 4e 01 08
08004A08  02 00 00 00 f0 4e 01 08
08004A10  01 00 00 00 00 4f 01 08
08004A18  05 00 00 00 10 4f 01 08
08004A20  03 00 00 00 20 4f 01 08
08004A28  07 00 00 00 30 4f 01 08
08004A30  05 00 00 00 40 4f 01 08
08004A38  04 00 00 00 50 4f 01 08
08004A40  0f 00 00 00 60 4f 01 08
```

so they point at the factory index arrays and the mode names keep following the language. The
thirteenth is "PCV". The factory records stay where they are, for anything else that uses them.

### 6.4 `0x08061FBA` — list capacity

```
08061FB8  01 23        movs    r3, #1
08061FBA  50 22        movs    r2, #0x50             80 rows
```

### 6.5 `0x08062058`, `0x080623DE`, `0x08062414` — the three menu hooks

```
08062052  00 21        movs    r1, #0
08062054  40 f2 0d 20  movw    r0, #0x20d
08062058  dc f7 ee fd  bl      #0x803ec38            pcv_hook_mode
0806205C  01 00        movs    r1, r0
0806205E  20 00        movs    r0, r4
08062060  02 f0 14 ff  bl      #0x8064e8c
080623DA  01 00        movs    r1, r0
080623DC  20 00        movs    r0, r4
080623DE  dc f7 45 fc  bl      #0x803ec6c            pcv_hook_rise
08062410  01 00        movs    r1, r0
08062412  20 00        movs    r0, r4
08062414  dc f7 f4 fb  bl      #0x803ec00            pcv_hook_mask
```

No factory routine is changed: only the three calls made by the list builder.

### 6.6 `0x080637C6` — visibility of the Target Vt row

```
080637C6  7f 01 f4 01 00 04 00 00
080637CE  ff ff ff ff ff ff ff ff
```

Variable `0x01F4` (Target Vt) is visible in Mode PAC only (mask `0x00000400`, bit 10). The method
of the row narrows that to "PAC with the PCV flag" (section 7.3). A new terminator follows.

### 6.7 `0x080F9778` — the therapy hook

```
080F9760  2d 03 0b 08 00 00 00 00 00 00 00 00 39 03 0b 08 49 03 0b 08 9d 03 0b 08 89 ec 03 08
```

The step of the two-level wave module now points to `pcv_wave_step` (`0x0803EC89`). The factory
routine `0x080B03A4` is not changed and is called first on every pass.

## 7. The payload

### 7.1 Where it is

`0x0803EA10`–`0x0803F0DF` (1744 bytes), in factory-erased flash of the configuration block,
right above the code of the *APAP Lowenstein* package (`0x0803E000`–`0x0803EA0B`). The room kept
for it ends at `0x0803F3FF`. The build checks that the area is erased in the input image.

### 7.2 Symbols

| Symbol | Address | What it is |
|---|---|---|
| `volume_stop` | `0x0803EA10` | clears the iVAPS variables the volume loop used |
| `pcv_text` | `0x0803EA40` | entry 25 of the Target Vt row |
| `pcv_on` | `0x0803EA9A` | the flag is 1 and Mode is PAC |
| `pcv_update_visible` | `0x0803EABE` | entry 12 of the Target Vt row |
| `pcv_rise_update_visible` | `0x0803EB08` | entry 12 of the Rise Time row |
| `pcv_set_commit` | `0x0803EB30` | entry 3 (store) of the option set of the Mode row |
| `pcv_set_load` | `0x0803EB80` | entry 2 (load) of the option set of the Mode row |
| `pcv_mode_text` | `0x0803EBBE` | entry 25 of the Mode row |
| `pcv_hook_mask` | `0x0803EC00` | called from `0x08062414` |
| `pcv_hook_mode` | `0x0803EC38` | called from `0x08062058` |
| `pcv_hook_rise` | `0x0803EC6C` | called from `0x080623DE` |
| `pcv_wave_step` | `0x0803EC88` | step of the two-level wave module |
| `pcv_vtable` | `0x0803EF14` | method table of the Target Vt row (the row points at `0x0803EF1C`) |
| `pcv_set_vtable` | `0x0803EF98` | method table of the option set of the Mode row (it points at `0x0803EFA0`) |
| `pcv_mode_vtable` | `0x0803EFD8` | method table of the Mode row (the row points at `0x0803EFE0`) |
| `pcv_rise_vtable` | `0x0803F05C` | method table of the Rise Time row (the row points at `0x0803F064`) |

`volume_start` is inlined in `pcv_wave_step`.

### 7.3 The menu routines

The condition used everywhere:

```
0803EA9A  08 b5        push    {r3, lr}
0803EA9C  40 f2 f5 10  movw    r0, #0x1f5            variable 0x1F5: the flag
0803EAA0  28 f0 91 fa  bl      #0x8066fc6            variable_get_by_id
0803EAA4  01 28        cmp     r0, #1
0803EAA6  08 d1        bne     #0x803eaba
0803EAA8  40 f2 0d 20  movw    r0, #0x20d            variable 0x20D: Mode
0803EAAC  28 f0 8b fa  bl      #0x8066fc6
0803EAB0  a0 f1 0a 03  sub.w   r3, r0, #0xa          1 if Mode is 10 (PAC)
0803EAB4  58 42        rsbs    r0, r3, #0
0803EAB6  58 41        adcs    r0, r3
0803EAB8  08 bd        pop     {r3, pc}
0803EABA  00 20        movs    r0, #0
0803EABC  fc e7        b       #0x803eab8
```

**The Mode row.** The hook lets the factory create the row and then, if it is a row with a page,
gives the option set and the row their own method tables:

```
0803EC38  08 b5        push    {r3, lr}
0803EC3A  27 f0 8b f8  bl      #0x8065d54            the factory creates the row
0803EC3E  68 b1        cbz     r0, #0x803ec5c
0803EC40  02 68        ldr     r2, [r0]
0803EC42  07 4b        ldr     r3, [pc, #0x1c]
0803EC44  9a 42        cmp     r2, r3                is its table 0x080F3714, a row with a page?
0803EC46  09 d1        bne     #0x803ec5c
0803EC48  43 69        ldr     r3, [r0, #0x14]       its page
0803EC4A  da 68        ldr     r2, [r3, #0xc]        the option set of the page
0803EC4C  05 4b        ldr     r3, [pc, #0x14]
0803EC4E  11 68        ldr     r1, [r2]
0803EC50  99 42        cmp     r1, r3                is its table the factory one, 0x080F567C?
0803EC52  01 bf        itttt   eq
0803EC54  04 4b        ldreq   r3, [pc, #0x10]
0803EC56  13 60        streq   r3, [r2]              option set: table = pcv_set_vtable + 8
0803EC58  40 33        addeq   r3, #0x40
0803EC5A  03 60        streq   r3, [r0]              row: table = pcv_mode_vtable + 8
0803EC5C  08 bd        pop     {r3, pc}
0803EC5E  00 bf        nop
0803EC60  14 37 0f 08
0803EC64  7c 56 0f 08
0803EC68  a0 ef 03 08
```

`pcv_set_vtable` is a copy of the factory table `0x080F5674` with the entries 2 and 3 replaced:

```
0803EF98  00 00 00 00 00 00 00 00 6f 58 06 08 75 58 06 08
0803EFA8  81 eb 03 08 31 eb 03 08 8d 58 06 08 93 58 06 08
0803EFB8  99 58 06 08 9f 58 06 08 a5 58 06 08 ad 58 06 08
0803EFC8  b3 58 06 08 b7 58 06 08 bb 58 06 08 00 00 00 00
```

Entry 2, load. After the factory load, Mode = PAC with the flag is shown as option 12:

```
0803EB80  10 b5        push    {r4, lr}
0803EB82  04 46        mov     r4, r0
0803EB84  04 30        adds    r0, #4
0803EB86  2b f0 ae fc  bl      #0x806a4e6            the factory load
0803EB8A  63 7e        ldrb    r3, [r4, #0x19]       the option shown
0803EB8C  0c 2b        cmp     r3, #0xc
0803EB8E  0b d1        bne     #0x803eba8
0803EB90  0a 21        movs    r1, #0xa
0803EB92  40 f2 0d 20  movw    r0, #0x20d
0803EB96  28 f0 72 f9  bl      #0x8066e7e            12 found stored (it should never be): Mode = PAC
0803EB9A  bd e8 10 40  pop.w   {r4, lr}
0803EB9E  01 21        movs    r1, #1
0803EBA0  40 f2 f5 10  movw    r0, #0x1f5
0803EBA4  28 f0 6b b9  b.w     #0x8066e7e            and the flag = 1
0803EBA8  0a 2b        cmp     r3, #0xa
0803EBAA  07 d1        bne     #0x803ebbc
0803EBAC  40 f2 f5 10  movw    r0, #0x1f5
0803EBB0  28 f0 09 fa  bl      #0x8066fc6            the flag
0803EBB4  01 28        cmp     r0, #1
0803EBB6  04 bf        itt     eq
0803EBB8  0c 23        moveq   r3, #0xc
0803EBBA  63 76        strbeq  r3, [r4, #0x19]       PAC with the flag: the option shown is 12
0803EBBC  10 bd        pop     {r4, pc}
```

Entry 3, store. Option 12 is handed to the factory store as option 10, and the flag is set; any
other option is stored as it is and the flag is cleared:

```
0803EB30  70 b5        push    {r4, r5, r6, lr}
0803EB32  05 46        mov     r5, r0
0803EB34  04 30        adds    r0, #4
0803EB36  6e 7e        ldrb    r6, [r5, #0x19]       the option shown
0803EB38  0c 2e        cmp     r6, #0xc
0803EB3A  0f d1        bne     #0x803eb5c
0803EB3C  0a 23        movs    r3, #0xa
0803EB3E  6b 76        strb    r3, [r5, #0x19]       option 12: the factory store gets option 10
0803EB40  01 23        movs    r3, #1
0803EB42  1a 46        mov     r2, r3
0803EB44  00 21        movs    r1, #0
0803EB46  2c f0 78 f9  bl      #0x806ae3a            the factory store
0803EB4A  01 21        movs    r1, #1
0803EB4C  04 46        mov     r4, r0
0803EB4E  40 f2 f5 10  movw    r0, #0x1f5
0803EB52  28 f0 94 f9  bl      #0x8066e7e            the flag = 1
0803EB56  6e 76        strb    r6, [r5, #0x19]       the option shown is 12 again
0803EB58  20 46        mov     r0, r4
0803EB5A  70 bd        pop     {r4, r5, r6, pc}
0803EB5C  01 23        movs    r3, #1
0803EB5E  1a 46        mov     r2, r3
0803EB60  00 21        movs    r1, #0
0803EB62  2c f0 6a f9  bl      #0x806ae3a            any other option: the factory store
0803EB66  04 46        mov     r4, r0
0803EB68  40 f2 f5 10  movw    r0, #0x1f5
0803EB6C  28 f0 2b fa  bl      #0x8066fc6            the flag
0803EB70  00 28        cmp     r0, #0
0803EB72  f1 d0        beq     #0x803eb58
0803EB74  00 21        movs    r1, #0
0803EB76  40 f2 f5 10  movw    r0, #0x1f5
0803EB7A  28 f0 80 f9  bl      #0x8066e7e            back to 0 if it was set
0803EB7E  eb e7        b       #0x803eb58
```

`pcv_mode_vtable` is a copy of the factory table `0x080F370C` with entry 25 replaced:

```
0803EFD8  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0803EFE8  89 d3 06 08 37 d4 06 08 05 e6 06 08 81 d3 06 08
0803EFF8  85 d3 06 08 00 00 00 00 00 00 00 00 ab d3 06 08
0803F008  87 d3 06 08 c3 e4 06 08 c9 e4 06 08 01 e5 06 08
0803F018  0b e5 06 08 c7 d5 06 08 c7 5b 06 08 43 d5 06 08
0803F028  d9 5b 06 08 f1 5b 06 08 c3 e5 06 08 69 e5 06 08
0803F038  85 e5 06 08 21 e6 06 08 89 e6 06 08 bf eb 03 08
0803F048  5d e7 06 08 00 00 00 00 00 00 00 00 00 00 00 00
0803F058  00 00 00 00
```

`pcv_mode_text` calls the factory routine and, when `pcv_on()`, writes the text of option 12 over
the text the factory wrote ("PAC").

**The Rise Time row.** `pcv_hook_rise` gives the row, if its table is the factory one, a copy of
that table with entry 12 replaced, and appends it:

```
0803F05C  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0803F06C  89 d3 06 08 37 d4 06 08 05 e6 06 08 81 d3 06 08
0803F07C  f5 62 06 08 00 00 00 00 00 00 00 00 01 63 06 08
0803F08C  87 d3 06 08 c3 e4 06 08 09 eb 03 08 01 e5 06 08
0803F09C  a9 63 06 08 c7 d5 06 08 9d 62 06 08 43 d5 06 08
0803F0AC  bb 62 06 08 d9 62 06 08 c3 e5 06 08 db 63 06 08
0803F0BC  85 e5 06 08 21 e6 06 08 89 e6 06 08 21 64 06 08
0803F0CC  29 64 06 08 2d 63 06 08 e3 63 06 08 19 64 06 08
0803F0DC  ed 63 06 08
```

`pcv_rise_update_visible` runs the factory entry 12 (`0x08066376`) and then, when `pcv_on()`, clears
bit 4 of the flag byte (hidden); it returns 1 if the bit changed.

**The Target Vt row.** `pcv_hook_mask` allocates `0x1C` bytes, runs the factory constructor of the
row edited in place with variable `0x1F4` and the units flag 0, sets the table to `pcv_vtable + 8`,
appends the row, and then jumps to the routine the Mask call went to before. `pcv_vtable` is a copy
of the factory table `0x080F2BB0` with two entries replaced:

```
0803EF14  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
0803EF24  89 d3 06 08 37 d4 06 08 05 e6 06 08 81 d3 06 08
0803EF34  f5 62 06 08 00 00 00 00 00 00 00 00 01 63 06 08
0803EF44  87 d3 06 08 c3 e4 06 08 bf ea 03 08 01 e5 06 08
0803EF54  0b e5 06 08 c7 d5 06 08 9d 62 06 08 43 d5 06 08
0803EF64  bb 62 06 08 d9 62 06 08 c3 e5 06 08 99 64 06 08
0803EF74  85 e5 06 08 21 e6 06 08 89 e6 06 08 41 ea 03 08
0803EF84  5d e7 06 08 2d 63 06 08 89 64 06 08 ab 64 06 08
0803EF94  b7 64 06 08
```

| Entry | Routine | What it does |
|---|---|---|
| 12 | `pcv_update_visible` | clears the flag if it is set while Mode is not PAC; then the factory routine; then clears bit 4 of the flag byte (hidden) unless `pcv_on()`; returns 1 if the bit changed |
| 25 | `pcv_text` | calls the factory routine, then writes its own text: string 318 "Off" for 0, otherwise the number the factory wrote followed by string 152 "ml". The row is created without the factory unit because the factory would also put it after "Off" |

The build compares every word of the four copies that is not replaced with the factory table in
the image. The source is in `src/pcv.c`; the disassembly in `payload/pcv.lst`.

### 7.4 The therapy routine

The start of `pcv_wave_step`:

```
0803EC88  2d e9 f0 4f  push.w  {r4, r5, r6, r7, r8, sb, sl, fp, lr}
0803EC8C  2d ed 06 8b  vpush   {d8, d9, d10}
0803EC90  97 4c        ldr     r4, [pc, #0x25c]      r4 = 0x2000E750, the integer variables
0803EC92  83 b0        sub     sp, #0xc
0803EC94  71 f0 86 fb  bl      #0x80b03a4            the factory step of the module, always
0803EC98  d4 f8 90 61  ldr.w   r6, [r4, #0x190]      ivar 0x64: state word
0803EC9C  ff f7 fd fe  bl      #0x803ea9a            pcv_on()
0803ECA0  33 0c        lsrs    r3, r6, #0x10
0803ECA2  1b 04        lsls    r3, r3, #0x10
0803ECA4  80 b9        cbnz    r0, #0x803ecc8        PCV on: go on past the return below
0803ECA6  93 4a        ldr     r2, [pc, #0x24c]
0803ECA8  93 42        cmp     r3, r2                PCV off: was the state word ours (0x9CB5xxxx)?
0803ECAA  08 d1        bne     #0x803ecbe
0803ECAC  b3 07        lsls    r3, r6, #0x1e
0803ECAE  01 d5        bpl     #0x803ecb4
0803ECB0  ff f7 ae fe  bl      #0x803ea10            if the volume loop had started: volume_stop
0803ECB4  00 23        movs    r3, #0
0803ECB6  c4 e9 64 33  strd    r3, r3, [r4, #0x190]  clear ivars 0x64 to 0x67
0803ECBA  c4 e9 66 33  strd    r3, r3, [r4, #0x198]
0803ECBE  03 b0        add     sp, #0xc
0803ECC0  bd ec 06 8b  vpop    {d8, d9, d10}
0803ECC4  bd e8 f0 8f  pop.w   {r4, r5, r6, r7, r8, sb, sl, fp, pc} return: only the factory step ran
```

The rest follows section 5 line by line; see `src/pcv.c` (`pcv_wave_step`, `volume_start`,
`volume_stop`) and `payload/pcv.lst`.

### 7.5 Firmware routines called

| Address | What it is |
|---|---|
| `0x08063D5C` | allocate |
| `0x0806645C` | constructor of the row edited in place |
| `0x08065D54` | creates the row of an option variable |
| `0x0806A4E6`, `0x0806AE3A` | factory load and store of an option accessor |
| `0x0806E736` | factory entry 25 of a row with a page |
| `0x08064E8C` | `scrollbar_add_item` |
| `0x080FF228` | the hook the Mask call had in the base image (in v25 `0x0803E0D0`) |
| `0x0806E4C8`, `0x08066500` | factory entries 12 and 25 of the row edited in place |
| `0x08066376` | factory entry 12 of the Rise Time row |
| `0x0806E4B2` | set or clear bits of the flag byte of an item |
| `0x08066FC6`, `0x08066E7E` | `variable_get_by_id`, `variable_set_by_id` |
| `0x0806D0CA` | text of a string id |
| `0x080B03A4` | factory step of the two-level wave module |
| `0x080A41C0` | factory step of the iVAPS ventilation estimator |
| `0x080ABB4C` | factory step of the iVAPS servo |
| `0x080BF1A0`, `0x080BDC42` | factory routines that set a filter of the estimator to a value |

### 7.6 RAM used

No new RAM. The routine keeps its state in four therapy integer variables that belong to the
iVAPS rate module (`0x080A1384`, which runs in Mode iVAPS only), and clears them when PCV ends:

| Variable | Use |
|---|---|
| ivar `0x64` | `0x9CB50000` + bit 1 (volume loop started) + bit 0 (high state) |
| ivar `0x65` | clock at the last change of state |
| ivar `0x66` | filtered pressure above EPAP (a float) |
| ivar `0x67` | running mean of the breath period, 10 ms |

With a volume target it also writes what Mode iVAPS writes: the iVAPS variables fvar `0x18`,
`0x1B`, `0x1C` and `0xAC`–`0xB6`, and the two factory objects at `0x200130C0` and `0x20017804`.
They are cleared when the target is set to Off or PCV ends. Entering Mode iVAPS later builds them
again (the factory enter routines).

## 8. Checksums

The firmware checks three CRC-16 values. The patch changes bytes in two of the three blocks:

| Block | Checksum at | Before → after |
|---|---|---|
| Configuration (`0x08004000`–`0x0803FFFF`) | `0x0803FFFE` | `dbb8` → `d68f` |
| Code (`0x08040000`–`0x080FFFFF`) | `0x080FFFFE` | `54fa` → `cd8d` |

`apply_patch.py` recomputes both. 2006 bytes differ between the base image and the patched one,
4 of them checksum bytes.

## 9. Testing

### 9.1 The therapy routine, in Unicorn (`tools/unit_test_pcv.py`)

```
python tools/unit_test_pcv.py <image> tools/sram_after_start_pac.bin
```

The test executes `pcv_wave_step` from the image, pass by pass, **together with the factory
routines it calls**: the iVAPS estimator, the iVAPS servo, the filter routines and the
therapy-variable getters run with the instructions of the image, on a copy of the machine's RAM
taken in the emulator after start-up in Mode PAC. Stand-ins are used for what needs the running
machine: the settings (a table), the factory wave step (it writes a marker, so that the test can
see whether its output was kept or replaced), fvar `0xAE`, and the patient, a one-compartment lung
(compliance, resistance) driven by the commanded pressure, with an optional inspiratory effort.

Output for the base + PCV image:

```
  pcv_wave_step at 0x0803EC88
  control, Mode PAC, flag 0: factory step only                       ok  factory calls 50, RAM bytes changed outside the two command words 0
  control, Mode S, flag left at 1: factory step only                 ok  factory calls 50, RAM bytes changed outside the two command words 0
  control, Mode iVAPS, flag left at 1: factory step only             ok  factory calls 50, RAM bytes changed outside the two command words 0
  control, Mode PAC, flag 0, Target Vt 400: factory step only        ok  factory calls 50, RAM bytes changed outside the two command words 0
  pure: period 4.00 s, 1.00 s at the high pressure                   ok  periods [400], passes high per breath 100.0
  pure: support between 0 and IPAP - EPAP = 10.0                     ok  got 0.000 .. 10.000
  pure: 63 % of the step after 70 ms (filter of breath.c)            ok  support 70 ms after the change: 6.35
  pure: every pass equals the model of breath.c                      ok  max difference 0.000000
  pure: low pressure is the EPAP setting                             ok
  pure: a patient breathing at 20 / min does not start breaths (15 / min kept) ok  8 breaths in the last 30 s
  volume, target 400 ml: tidal volume settles on the target          ok  last minute: mean 400 ml, 399 .. 400, peak support 10.6, breaths 15
  volume: starts from EPAP + 2 and climbs                            ok  first breaths ['172', '239', '285'] ml
  volume: a stiffer lung (40 -> 25 ml/cmH2O) is compensated          ok  before 400 ml at 10.6 cmH2O, after 400 ml at 16.1 cmH2O
  ceiling: target out of reach, support stays at IPAP - EPAP = 8.0   ok  peak support 8.00, tidal volume 303 ml
  floor: small target, support stays at 2.0 above EPAP               ok  peak support 2.00, tidal volume 111 ml
  trigger: breaths follow the patient (20 / min, backup 15 / min)    ok  20 breaths in the last minute
  trigger: volume per breath held near the target                    ok  mean 396 ml at 8.3 cmH2O
  leaving: PCV off gives the borrowed variables back                 ok
  menu: load with Mode = PAC and the flag set shows option 12 (PCV)  ok
  menu: load with Mode = PAC without the flag shows option 10 (PAC)  ok
  menu: load with Mode = ASV shows option 7, whatever the flag       ok
  menu: storing option 12 from ASV stores Mode = PAC and the flag = 1 ok  values given to the factory store: [10]
  menu: storing option 12 from PAC keeps Mode = PAC and sets the flag ok
  menu: storing option 10 (PAC) while in PCV clears the flag         ok
  menu: storing option 9 (iVAPS) while in PCV stores iVAPS and clears the flag ok
  menu: storing another mode without PCV touches nothing else        ok
  menu: a stored Mode = 12 (should never exist) is put right on load ok
RESULT: ALL OK
```

and for v26:

```
  pcv_wave_step at 0x0803EC88
  control, Mode PAC, flag 0: factory step only                       ok  factory calls 50, RAM bytes changed outside the two command words 0
  control, Mode S, flag left at 1: factory step only                 ok  factory calls 50, RAM bytes changed outside the two command words 0
  control, Mode iVAPS, flag left at 1: factory step only             ok  factory calls 50, RAM bytes changed outside the two command words 0
  control, Mode PAC, flag 0, Target Vt 400: factory step only        ok  factory calls 50, RAM bytes changed outside the two command words 0
  pure: period 4.00 s, 1.00 s at the high pressure                   ok  periods [400], passes high per breath 100.0
  pure: support between 0 and IPAP - EPAP = 10.0                     ok  got 0.000 .. 10.000
  pure: 63 % of the step after 70 ms (filter of breath.c)            ok  support 70 ms after the change: 6.35
  pure: every pass equals the model of breath.c                      ok  max difference 0.000000
  pure: low pressure is the EPAP setting                             ok
  pure: a patient breathing at 20 / min does not start breaths (15 / min kept) ok  8 breaths in the last 30 s
  volume, target 400 ml: tidal volume settles on the target          ok  last minute: mean 400 ml, 399 .. 400, peak support 10.6, breaths 15
  volume: starts from EPAP + 2 and climbs                            ok  first breaths ['172', '239', '285'] ml
  volume: a stiffer lung (40 -> 25 ml/cmH2O) is compensated          ok  before 400 ml at 10.6 cmH2O, after 400 ml at 16.1 cmH2O
  ceiling: target out of reach, support stays at IPAP - EPAP = 8.0   ok  peak support 8.00, tidal volume 303 ml
  floor: small target, support stays at 2.0 above EPAP               ok  peak support 2.00, tidal volume 111 ml
  trigger: breaths follow the patient (20 / min, backup 15 / min)    ok  20 breaths in the last minute
  trigger: volume per breath held near the target                    ok  mean 396 ml at 8.3 cmH2O
  leaving: PCV off gives the borrowed variables back                 ok
  menu: load with Mode = PAC and the flag set shows option 12 (PCV)  ok
  menu: load with Mode = PAC without the flag shows option 10 (PAC)  ok
  menu: load with Mode = ASV shows option 7, whatever the flag       ok
  menu: storing option 12 from ASV stores Mode = PAC and the flag = 1 ok  values given to the factory store: [10]
  menu: storing option 12 from PAC keeps Mode = PAC and sets the flag ok
  menu: storing option 10 (PAC) while in PCV clears the flag         ok
  menu: storing option 9 (iVAPS) while in PCV stores iVAPS and clears the flag ok
  menu: storing another mode without PCV touches nothing else        ok
  menu: a stored Mode = 12 (should never exist) is put right on load ok
RESULT: ALL OK
```

What the lines mean:

- **control**: with PCV off (Mode PAC without the flag; other modes even with the flag left set)
  only the factory step runs and not one byte of RAM differs from a run of the factory step alone.
- **pure**: without a volume target the pressure is the square wave of the settings; every pass
  equals a model of `breath.c` written in the test; a patient effort does not start breaths.
- **volume**: with a target of 400 ml the tidal volume of the simulated lung settles on 400 ml; when
  the lung is made stiffer the pressure rises until the volume is back.
- **ceiling**, **floor**: a target out of reach leaves the pressure at IPAP; a small target leaves
  it at EPAP + 2.
- **trigger**: a patient breathing at 20 / min with a backup rate of 15 / min gets 20 breaths, each
  close to the target volume.
- **leaving**: when PCV ends the borrowed variables are cleared.
- **menu**: `pcv_set_load` and `pcv_set_commit` run on a made-up option set, with stand-ins for the
  factory load and store. PCV is shown as option 12 and stored as Mode = PAC with the flag; choosing
  another mode clears the flag; the value 12 never reaches the factory store.

On an unpatched image the tool reports that there is nothing to run.

### 9.2 Emulator

The images were run in this project's emulator of the machine (STM32F407 with the display and the
dial; headless, the keys are injected and the frame buffer is saved). The emulator has no blower
and no patient. The images run are byte for byte the two final images (the SHA-1 values in the
table at the top of this file). Screenshots are in `screens/`.

**The Mode page, v26.**

| Step | Result | Screenshot |
|---|---|---|
| Settings, two steps down | The Mode row is right below the Therapy heading; it reads ASV | `01` |
| Press the dial on it | The Mode page opens on the current mode | `02` |
| Five steps | "PCV" is the last option, after "AutoSet for Her" | `03` |
| Press | Stored: the Mode row reads **PCV**, and the rows of Mode PAC follow | `04` |
| Six steps down | IPAP, EPAP, Resp. Rate, Ti, Trigger, then *Target Vt — Off*; there is no Rise Time row | `05` |
| One step down | The next row is Mask | `06` |
| Press on Mode again | The page shows PCV as the current option | `13` |
| Two steps back, press | PAC highlighted; stored: the Mode row reads PAC | `14`, `15` |
| Six steps down | Ti, **Rise Time**, Trigger: the Rise Time row is back, and there is no Target Vt | `16` |
| From PCV: Mode page, three steps back, press | The Mode row reads iVAPS, with the rows of Mode iVAPS | `22` |
| Mode page, one step, press | The Mode row reads PAC: plain Mode PAC, not PCV | `23` |

The page has no Cancel row: turning the dial past "PCV" leaves the cursor on it.

**Control, v26: Mode PAC chosen on the same page.** The Mode row reads PAC (`07`, `08`); the list
is IPAP, EPAP, Resp. Rate, Ti, Rise Time, Trigger, Mask, with no Target Vt (`09`, `10`).

**The list of Mode PCV against the list of Mode PAC, v26.** Both lists have the same number of
rows (PCV has Target Vt and no Rise Time). They were walked 12 steps down from the Mode row and the
frames compared by a script, row band by row band, leaving out the scroll bar. The bands differ
only where they should: the Mode row (PCV / PAC) and the two rows that hold Rise Time and Trigger
in PAC and Trigger and Target Vt in PCV. From Mask down every band is identical in every step
(Mask, Comfort, Ramp Time, Accessories, Tube, AB Filter; pair `11` / `12`). The rest of the list was not
walked; nothing in the patch looks at rows below Mask.

**Calls of the injected menu routines** (counted in the same runs): `pcv_set_load` once per opening
of the Mode page and `pcv_set_commit` once per choice (1 and 1 with one choice, 2 and 2 with two,
3 and 3 with three).

**Target Vt, v26.** From the Mode row in PCV, six steps down, press: edit state showing Off (`17`);
eight steps: 400ml (`18`); press: stored, *Target Vt — 400ml* (`19`).

**Therapy, v26** (PCV chosen, therapy started with the power key, about 6 s of therapy; counts of
passes through each routine):

| Run | `pcv_wave_step` | factory wave step `0x080B03A4` | estimator `0x080A41C0` | servo `0x080ABB4C` | final command `0x080BC992` | Faults |
|---|---|---|---|---|---|---|
| Reference: v25, Mode PAC | — | 577 | 0 | 0 | 577 | 0 |
| v26, PCV, Target Vt Off (`20`) | 601 | 601 | 0 | 0 | 601 | 0 |
| v26, PCV, Target Vt 400 ml (`21`) | 601 | 601 | 601 | 601 | 601 | 0 |

RAM at the end of the runs:

- Target Vt Off: state word ivar `0x64` = `0x9CB50000`; commanded low pressure fvar `0x28` = 4.0
  (the EPAP setting); commanded pressure above it fvar `0x29` = 5.20, which is 6.0 (IPAP − EPAP) one
  pass into its fall (6.0 × 0.866); final command fvar `0x2A` = 9.20 = 4.0 + 5.20. Compared with the
  reference run in Mode PAC, the therapy variables that differ are the clock, the breath progress,
  fvar `0x29` and `0x2A`, the four state words of the patch and a few measured values; the iVAPS
  variables are all 0.
- Target Vt 400 ml: state word `0x9CB50002` (volume loop started); target ventilation fvar `0x18` =
  4.0 L/min (400 ml × 10 / min); fvar `0x1C` = 2.0 (floor) and fvar `0x1B` = 6.0 (IPAP − EPAP); the
  estimator ran and filled its variables (fvar `0xAF` = 3.86, `0xB2` = 2.10, errors `0xB4` = −0.47 and
  `0xB5` = −0.99: no flow in the emulator, so the measured ventilation falls away from the target);
  servo output fvar `0xAC` = 0 (hold flag, see below); commanded pressure above EPAP fvar `0x29` =
  1.73, which is the floor of 2.0 one pass into its fall; final command 5.73. Against the reference
  run, the variables that differ beyond those of the run with Target Vt Off are fvar `0x18`, `0x1B`,
  `0x1C`, `0xAD`, `0xAF` and `0xB1`–`0xB5`, all of them variables of Mode iVAPS. No other therapy
  variable changed: writing the iVAPS target while in Mode PAC had no effect outside the volume loop.

**Base + PCV.** The same on the base + PCV image. PCV chosen on the Mode page: the Mode row reads PCV
(`24`); *Target Vt — 400ml* stored (`25`); therapy started (`26`). Counts: `pcv_wave_step` 602, factory
wave step 602, estimator 602, servo 602, final command 602; no fault. RAM at the end as in v26: state
word `0x9CB50002`, target 4.0 L/min, floor 2.0, room 6.0, servo output 0, pressure above EPAP 1.5 (the
floor two passes into its fall), final command 5.5. In a second run PCV was chosen, the page opened
again and PAC chosen: the Mode row reads PAC (`27`). The other steps were not repeated on this image.

**Window memory.** Free bytes of the display library's block after start-up: 5592 in base + PCV (5696 in
the base image), 236 in v26 (340 in v25). That is two windows of 52 bytes: the Target Vt row and the
13th row of the Mode page.

**What the emulator cannot show.** Without a patient the factory hold flag (ivar `0x76`) is 1, and
the factory servo then keeps its output at 0: with a volume target the pressure in the emulator
stays at the floor, EPAP + 2. That the pressure climbs to hold a volume is shown by section 9.1
only, where the hold flag is 0 and a simulated lung breathes.

### 9.3 Package checks

| Check | Result |
|---|---|
| `apply_patch.py` on each input, compared with the image built from source; `--revert` back to the input | identical, both variants |
| `src/build_payload.py`: the payload rebuilt from `src/pcv.c`, the two hook instructions and the table pointer recomputed | identical to `payload/pcv_code.bin` and to `patch.json`, both variants |
| `tools/check_stack.py`: no byte in the airbreak-plus area, in its other code caves or in the injected code of the packages behind each input; the injected code and the strings replace erased flash only; the hooks branch into the injected code | OK, both variants |
| `tools/check_readme.py`: every address and byte quoted in this file | OK |
| Build: the 30 untouched words of `pcv_vtable` equal the factory table; the three block CRCs of each output are valid | OK |

### 9.4 Not tested

- **Anything on a device.** No image of this folder was written to a machine by this work.
- **Anything with a person or a test lung.** The lung of section 9.1 is a formula.
- Real pressure: whether the blower follows a 70 ms change, how the pressure overshoots, what the
  mask leak does to the measured volume. The estimator uses the factory leak-compensated flow; how
  good that is with a square pressure wave is unknown.
- Alarms. There is no alarm for a volume that is not reached, for a disconnection or for apnea
  beyond what the firmware does in Mode PAC.
- The report screens, the data card and the remote report while PCV runs. They will describe the
  night as Mode PAC.
- The texts in languages other than English on the screen (they are built and checked for
  characters, not looked at).
- Keeping the two settings across a power cycle (the variables are factory stored settings; not
  exercised here).
- Long runs, the ramp (Ramp Time) together with PCV, and SmartStart.

## 10. Notes

- In PCV the machine *is* in Mode PAC for everything the patch does not replace: limits of the
  settings, ramp, humidifier, reports.
- The Mode variable now accepts the value 12, because the page needs a 13th option. The Mode row
  never stores it. Anything else that wrote 12 to Mode (nothing in these images was found to) would
  put the firmware in a mode it has no tables for until the Mode row next loads its value.
- The Trigger row stays visible in PCV and is used only with a volume target.
- In the emulator there is no patient: the factory hold flag (ivar `0x76`) is 1 there, and the
  factory servo then keeps its output at 0. With a target set the emulator therefore shows the
  pressure at the floor, EPAP + 2. The climb of the pressure is shown by section 9.1 only.
- Window memory after start-up with the patch: see section 9.2.
- This package leaves the numeric Reminder variables RCF (`0x0098`), RCM (`0x0099`) and RCW
  (`0x009B`) free.

## 11. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc` (built with 12.2, `-Os`). It compiles `src/pcv.c` at `0x0803EA10` once
per variant (the only difference is the address the Mask hook jumps to afterwards), compares the
result with `payload/pcv_code.bin`, and recomputes the two hook instructions and the table pointer
from the symbol addresses.

## 12. The v25 variant (`from_v25/`)

v25 → v26. 12 regions, 2172 bytes; 2004 bytes differ between v25 and v26, 4
of them checksum bytes (configuration block `8174` to `ecaa`, code block
`2a51` to `11e2`). Same payload address, same symbols, same strings, same
descriptors, same therapy hook. What differs from the base variant:

| Region | Address | Bytes | Before | After |
|---|---|---|---|---|
| payload_code | 0x0803EA10 | 1744 | erased | `payload/pcv_code.bin` of `from_v25/` |
| list_capacity | 0x08061FBA | 1 | 55 | 56 |
| hook_mask | 0x08062414 | 4 | dbf75cfe | dcf7f4fb |
| menu_registry_record | 0x080637EE | 8 | erased | 7f01f40100040000 |

- The Mask call at `0x08062414` goes to `lw_hook_mask` (`0x0803E0D0`) of *APAP Lowenstein* in v25;
  `pcv_hook_mask` jumps there after adding its row. This is the only difference in the payload
  (3 bytes of one branch instruction).
- The list capacity was 85 in v25 and becomes 86.
- The registry of v25 ends at `0x080637EE`, where the record is written.

## 13. Every address of the feature

| Address | What |
|---|---|
| `0x0800825C` | descriptor of RDH `0x01F4`: Target Vt |
| `0x08008278` | descriptor of RDW `0x01F5`: the PCV flag |
| `0x0800858D`, `0x08008594` | Mode descriptor: number of options, string of the first option |
| `0x0803DA10`–`0x0803DA8D` | string record of Target Vt, index arrays, pointer slots, texts |
| `0x0803DB00`–`0x0803DB67` | 13 string records: the options of Mode |
| `0x0803EA10`–`0x0803F0DF` | payload |
| `0x08061FBA` | list capacity |
| `0x08062058` | hook: creation of the Mode row |
| `0x080623DE` | hook: append of the Rise Time row |
| `0x08062414` | hook: append of the Mask row |
| `0x080637C6` (base), `0x080637EE` (v25) | one registry record |
| `0x080F9778` | step pointer of the two-level wave module |
| `0x0803FFFE`, `0x080FFFFE` | block checksums |
| `0x2000E8E0`–`0x2000E8EF` | ivars `0x64`–`0x67` (state, RAM) |
| `0x200130C0`, `0x20017804` | factory iVAPS estimator and servo objects (RAM, used with a volume target) |
