# Mode HFT (high flow therapy) for SX567-0401 ASV

> **Proof of concept. Nothing in this patch was run on a device or on a person.** It was built from the
> user's guide of the ResMed Lumis HFT, from patents and from bench papers, and tested in two emulators.
> A machine with this patch is not a Lumis HFT: section 10 lists what differs and section 9 what was and
> was not proven. The tools of this folder only produce files; nothing here writes to a device.

## Revision 2026-12-12

Two things changed since the build of 2026-11-23.

1. **The iVAPS block keeps its factory table (2026-11-25).** In Mode HFT the rows between Mode and the
   "Accessories" header are hidden by giving each a copy of its method table with the visibility entry
   replaced. The menu package that selects the four iVAPS rows as one block (Target Va and the read-only
   MV, Vt and Vt/kg) and previews the three values while Target Va is edited recognises its rows by the
   address of the factory table (`0x080F2BB8`): with a copy in its place, the block selection and the live
   preview stopped working in Mode iVAPS, on every image built with the earlier HFT package. Those four rows
   are now left with their factory table. They are shown only in Mode iVAPS by their own rule, so in HFT
   (Mode CPAP inside the machine) they are hidden without any help.
2. **The input of the `from_v27` variant is the output of the *APAP F&P* package** (`from_v26/` there),
   `737f78435a1dd2b5c766b8b111d2efc03999698a`, as revised on 2026-12-12; the output is
   `e5988a2d3a25d1e88ec62d8a21f3763dc9675f7c`, the image the *All languages* package takes. The folder keeps
   the name `from_v27`. (The author's own device images have one more step between the two packages, which
   is not part of this collection; their hashes are therefore not the ones given here.)

| Variant | Input | Output |
|---|---|---|
| `.` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` | `3299f777d4411447edcf0b97e1ad76f4454f51b5` |
| `from_v27` | `737f78435a1dd2b5c766b8b111d2efc03999698a` | `e5988a2d3a25d1e88ec62d8a21f3763dc9675f7c` |

Run on this revision: apply / revert on both variants; `src/build_payload.py`; `tools/check_stack.py`;
`tools/unit_test_hft.py` on both output images (RESULT ALL OK). In the emulator, without a window, on an
image of the author's own build: the Settings list in Mode HFT (Mode, Flow, then Accessories and what
follows) is, frame by frame, the same as before the packages ahead of this one were revised. The other
emulator runs of section 9.2 were not repeated.

### Input images, and what this patch needs from airbreak-plus

No variant can be applied to a factory image; `apply_patch.py` refuses any input whose SHA-1 is not the
expected one. From a factory image the shortest path is:

| Step | SHA-1 |
|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | `3299f777d4411447edcf0b97e1ad76f4454f51b5` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP*
package repackages that output as a byte-exact patch and lists the option set that produces it. This patch
uses, of that base, the custom-settings framework of airbreak-plus (a reclaimed Reminder numeric variable,
RCW `0x009B`, for the mark and the Flow setting; the hook at the Mask call) and the Mode list of the base
image, to which it adds its option. A factory image patched with a smaller airbreak-plus option set was
not tried.

> **State of this document.** The sections below were written for the builds of 2026-11-23 and earlier.
> Where they give the SHA-1 of an image, checksums or byte listings of the payload, or call the input of
> `from_v27` "v27" with another hash, this section is the one that holds.

## Revision 2026-11-23

Three things changed after the first build of this package (outputs `a08eac01...` and `93dfe1b1...`):

1. **The name of the mode follows the language in use.** The Mode page showed the name in the language
   in use but, once the mode was chosen, the Mode row of the list showed the English text. The routine
   that writes that text (`hft_mode_text`) took the string with the firmware routine at `0x0806D0CA`,
   which always returns the text of the first language (English). It now calls `0x0806D09E`, the routine
   the factory code uses for the same purpose. Only the target of that one call changed. The same call
   was found in the PCV package (the "Off" of Target Vt) and in the APAP F&P package (the "On" / "Off"
   of SensAwake) and corrected there in the same way, so the input of the `from_v27` variant changed too.
2. **The mode is called "HFT" in every language**, Portuguese included (the first build had "TAF" in
   Portuguese). The ResMed Lumis HFT keeps "HFT" in the seven language sections of its guide (HFT mode,
   HFT-Modus, mode HFT, modalità HFT, HFT-modus, modo HFT, modo HFT).
3. **The output of the `from_v27` variant is called v29a.** The *All languages* package of this folder
   takes it as its input and produces two images: v29 (the seven languages of the firmware, with the
   Language setting edited on its own row) and v29i (Italiano in place of Français, with the Language page
   as the factory builds it). Nothing in the image changed because of the label.

| Variant | Input | Output of the first build | Output now |
|---|---|---|---|
| `.` | `60d7846b...` (unchanged) | `a08eac01f21997e9dd073cbc445c8cecf49010bb` | `787b282103d1f5ecb3bed87bfb730fd5f473855d` |
| `from_v27` (v29a) | `20c7dbaf5345af4e0c9835489508cb6cb6d19987` (was `c0c7c30a...`) | `93dfe1b1ac5af2b7d26d25a7df78010ba2489ade` | `348b494187a66c66932bf8c52ec941d58fc4befd` |

Checked on screen after the changes, on both variants: French "Mode HFT / Débit 25", Spanish "Modo HFT /
Flujo 25", Portuguese "Modo HFT / Fluxo 25", and the Mode page with HFT as its last entry (section 9.2).
Apply / revert, `src/build_payload.py`, `tools/check_stack.py` and `tools/unit_test_hft.py` (29 checks)
pass on the new files. The other emulator runs of section 9.2 were made on the first build and were not
repeated: the code they exercise is the same.

The patch adds a mode that delivers a constant flow through a nasal cannula instead of a pressure through
a mask:

- A new entry **HFT** (the same name in every language, as on the ResMed Lumis HFT), the last one on the page of the **Mode** setting of the
  clinical Settings list. Once chosen, the Mode row reads "HFT".
- Inside the machine HFT is **Mode CPAP plus a stored mark**. The firmware never gets a Mode value it does
  not know, and everything that leaves the machine (data card, reports, modem) describes the night as
  Mode CPAP.
- In HFT the list shows one setting, **Flow**, 15 to 40 L/min in steps of 1 (the range of the Lumis HFT),
  default 25, right below Mode. Set Pressure, Mask, Ramp Time, EPR and the other rows of the Therapy and
  Comfort sections are hidden, and so is the "Comfort" heading. The climate rows (Climate Ctrl, Tube Temp,
  Humidity Level) stay under the factory's own rule: they appear when a heated tube or a humidifier is
  attached. From the **Accessories** heading down the list is the one of every other mode.
- The therapy is a **flow servo**: every 20 ms the pressure of the CPAP mode is moved so that the total
  flow measured by the device stays at the Flow setting, between 2 and 25 cmH₂O (25 is the maximum
  operating pressure of the Lumis HFT), changing by no more than 0.5 cmH₂O per second. It does not follow
  the breathing and has no automatic adjustment of any other kind.
- **Blocked tube.** When the pressure has been at the ceiling for 20 s with less than half the flow asked
  for, the factory alert "Tubing blocked, check your tubing" is raised: therapy stops and the factory
  message is shown; OK clears it. It is the message the Lumis HFT shows.
- **Drying.** With a humidifier attached, the factory cool-down after therapy (heaters off, a gentle
  airflow) lasts 90 minutes in HFT instead of 30.
- **Every other mode is unchanged**, Mode CPAP included: each injected routine first calls what was there
  and does nothing else unless the mark is set and Mode is CPAP (section 8).

The Settings list in Mode HFT, from the top (no heated tube, no humidifier): Therapy (heading), Mode (HFT),
**Flow**, Accessories (heading), Tube, AB Filter, and the rest of the list as in the other modes.

There are two variants of the same patch, for two input images (ASV line only):

| Folder | Input → output (files of `Fase1/Finais/Novos`) | SHA-1 in → out |
|---|---|---|
| `.` | base → base + this patch: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401.bin` → `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-HFT.bin` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` → `787b282103d1f5ecb3bed87bfb730fd5f473855d` |
| `from_v27/` | v27 → **v29a**: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v27_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin` → `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29a_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin` | `20c7dbaf5345af4e0c9835489508cb6cb6d19987` → `348b494187a66c66932bf8c52ec941d58fc4befd` |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. The v27 image is the output of the
*APAP F&P* package (`from_v26/`), build of 2026-11-23. The output of the `from_v27` variant is kept under the
label **v29a**; the images called v29 and v29i are outputs of the *All languages* package, which is applied on v29a. There is no v28 in this chain: that label belongs
to the archived *Sd_Relief* image.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch for the base image: 13 regions (1994 bytes) with the bytes before and after |
| `apply_patch.py` | Applies or reverts the patch (Python 3 standard library only) |
| `payload/hft_code.bin` | 1704 bytes of code and three method tables injected at `0x0803B120` |
| `payload/hft.lst`, `payload/hft.sym` | Disassembly and symbol map of the payload |
| `src/hft.c` | Source of the payload (one source for both variants) |
| `src/build_payload.py`, `src/variants.json` | Rebuild the payload of each variant and compare it with `payload/` and `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/unit_test_hft.py` | Runs the injected therapy and timer routines of an image in Unicorn (section 9.1) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 9.3) |
| `screens/` | Emulator screenshots referred to in section 9.2 |
| `from_v27/` | The other variant: `patch.json` (13 regions, 2030 bytes), `apply_patch.py`, `payload/` (1724 bytes), `tools/annotations.json` |

## 2. Applying the patch

```
python apply_patch.py <input image> <output image>
python apply_patch.py --revert <patched image> <restored image>
python apply_patch.py --check <image>                 # says what the image is
python apply_patch.py --list                          # lists every region
python from_v27/apply_patch.py <v27 image> <v29a image>
```

`apply_patch.py` is strict: the input must have the SHA-1 written in `patch.json`, every region must hold
exactly the expected bytes, and the result must have the expected SHA-1; otherwise nothing is written.
The two image checksums the patch changes are part of the result. Apply and revert were run on both
variants and give back the images of the table byte for byte.

## 3. How the mode is stored

The firmware keeps Mode in the option variable MOP (id `0x020D`). HFT is never written there. It is:

- MOP = 0 (CPAP), and
- the numeric variable **RCW, id `0x009B`**, at 100 or more.

RCW was the period of a reminder in the airbreak-plus base (1 to 24, default 6); it is the only numeric
variable of the persistent group CSG (list at `0x080639B0`) that the v27 image does not use. Having one
variable only, the mark and the setting share it:

| Stored value | Meaning |
|---|---|
| 100 + flow (115 to 140) | HFT is on, with this flow |
| below 100 | HFT is off; the value is the flow last used, or whatever the variable held before the patch |

A machine whose stored settings come from before the patch therefore does not enter HFT by itself: the old
values (1 to 24) read as "off". Choosing HFT on the Mode page stores MOP = CPAP and RCW = 100 + flow, and
sets EPR, Ramp Time and (in the `from_v27` variant, which has the KairosPAP package) KPAP to Off, since their rows
are hidden in this mode and each of them would move the pressure. Choosing any other mode stores RCW back
below 100; so does the Flow row when it finds the mark set with a Mode that is not CPAP. The mark cannot be
shared with the ones of the PCV and APAP F&P packages: each package clears its own when the mode is not
its own.

## 4. What is changed: the regions

Base variant (13 regions, 1994 bytes; plus the two image checksums, which `apply_patch.py`
recomputes):

| Address | Bytes | Kind | What |
|---|---|---|---|
| `0x08005CA0` | 28 | data | Numeric variable RCW (id 0x009B) descriptor: reclaimed Reminder variable -> "Flow": 0 to 140, default 25; 100 + flow while the mode is HFT, the remembered flow otherwise |
| `0x0800858D` | 1 | data | Option variable MOP (Mode, id 0x020D) descriptor: number of options 12 -> 13 |
| `0x08008594` | 2 | data | MOP descriptor: string of the first option 241 -> 28104 (13 consecutive new records) |
| `0x0803B000` | 126 | data | New string record in erased configuration-block flash: id 28084 "Flow" in the seven languages; index arrays, raw pointers and texts of the new strings ("Flow", "Débit", "Durchfluss", "Flusso", "Flujo", "Fluxo", "HFT") |
| `0x0803B0A0` | 104 | data | String records 28104 to 28116, the options of Mode in the order of the stored values: copies of the 12 records in use and "HFT" (the same text in the seven languages, as in the Lumis HFT) |
| `0x0803B120` | 1704 | payload | Injected code (hft.c): Mode page option, Flow row, hiding of the other rows in HFT, flow servo with the blocked-tube alert, drying time; in factory-erased flash of the configuration block |
| `0x08061FBA` | 1 | code | Clinical Settings list capacity 79 -> 80 (immediate of movs r2, #n) |
| `0x08062058` | 4 | hook | Clinical Settings list: the call that creates the Mode row, bl 0x08065D54 -> bl hft_hook_mode |
| `0x08062414` | 4 | hook | Clinical Settings list: the call that appends the Mask row, bl 0x080FF228 (airbreak's therapy-section hook) -> bl hft_hook_mask |
| `0x0806268E` | 4 | hook | Clinical Settings list: the call that appends the "Accessories" header, bl scrollbar_add_item -> bl hft_hook_accessories |
| `0x080637C6` | 8 | data | airbreak custom-menu registry: one record {container 0x7F, numeric, variable 0x009B, mode mask 0x00000001 = CPAP} in place of the terminator |
| `0x080F88D8` | 4 | data | Method table of the factory CPAP module: pass routine 0x080A1C0F -> hft_cpap_step (which calls it first) |
| `0x080F9DCC` | 4 | data | Method table of the timers of the humidifier state machine: entry 3, "has this time passed?", 0x080EBF3B -> hft_timer_elapsed (in HFT the 30 minutes of the cool-down become 90; then it calls the old routine) |

Variant `from_v27` (13 regions, 2030 bytes):

| Address | Bytes | Kind | What |
|---|---|---|---|
| `0x08005CA0` | 28 | data | Numeric variable RCW (id 0x009B) descriptor: reclaimed Reminder variable -> "Flow": 0 to 140, default 25; 100 + flow while the mode is HFT, the remembered flow otherwise |
| `0x0800858D` | 1 | data | Option variable MOP (Mode, id 0x020D) descriptor: number of options 14 -> 15 |
| `0x08008594` | 2 | data | MOP descriptor: string of the first option 28564 -> 28104 (15 consecutive new records) |
| `0x0803B000` | 126 | data | New string record in erased configuration-block flash: id 28084 "Flow" in the seven languages; index arrays, raw pointers and texts of the new strings ("Flow", "Débit", "Durchfluss", "Flusso", "Flujo", "Fluxo", "HFT") |
| `0x0803B0A0` | 120 | data | String records 28104 to 28118, the options of Mode in the order of the stored values: copies of the 14 records in use and "HFT" (the same text in the seven languages, as in the Lumis HFT) |
| `0x0803B120` | 1724 | payload | Injected code (hft.c): Mode page option, Flow row, hiding of the other rows in HFT, flow servo with the blocked-tube alert, drying time; in factory-erased flash of the configuration block |
| `0x08061FBA` | 1 | code | Clinical Settings list capacity 87 -> 88 (immediate of movs r2, #n) |
| `0x08062058` | 4 | hook | Clinical Settings list: the call that creates the Mode row, bl 0x0803C2A4 (the hook of the Mode APAP F&P package) -> bl hft_hook_mode |
| `0x08062414` | 4 | hook | Clinical Settings list: the call that appends the Mask row, bl 0x0803EC00 (the hook of the Mode PCV package) -> bl hft_hook_mask |
| `0x0806268E` | 4 | hook | Clinical Settings list: the call that appends the "Accessories" header, bl scrollbar_add_item -> bl hft_hook_accessories |
| `0x080637FE` | 8 | data | airbreak custom-menu registry: one record {container 0x7F, numeric, variable 0x009B, mode mask 0x00000001 = CPAP} in place of the terminator |
| `0x080F88D8` | 4 | data | Method table of the factory CPAP module: pass routine 0x080A1C0F -> hft_cpap_step (which calls it first) |
| `0x080F9DCC` | 4 | data | Method table of the timers of the humidifier state machine: entry 3, "has this time passed?", 0x080EBF3B -> hft_timer_elapsed (in HFT the 30 minutes of the cool-down become 90; then it calls the old routine) |

Everything new lies in `0x0803B000`–`0x0803B9FF`, flash that is erased (`0xFF`) in both input images, below
the second area of the APAP Lowenstein package (`0x0803BA00`):

| Range | Content |
|---|---|
| `0x0803B000`–`0x0803B081` | String record of "Flow" (id 28084 = (`0x0803B000` − `0x08004260`) / 8), the per-language index arrays, eight raw string pointers and the texts |
| `0x0803B0A0`– | String records 28104 onwards, the options of Mode in the order of the stored values: copies of the records in use, then "HFT" |
| `0x0803B120`– | Code and method tables (`payload/hft_code.bin`): 1704 bytes to 0x0803B7C7 in the base variant, 1724 bytes to 0x0803B7DB in `from_v27` (SHA-1 `2c51e9911d7f6b5c36aed0707b266644fe1c520e` and `e94375af71b1fb02853a54ee357fd2e306722aed`) |

Texts in the seven languages of the firmware (EN, FR, DE, IT, ES, PT, NL): Flow, Débit, Durchfluss, Flusso,
Flujo, Fluxo, Flow (the words of the Lumis HFT user's guide); the name of the mode is HFT in all of them.

## 5. Hooks and injections, one by one

Symbols of the payload:

| Symbol | base variant | `from_v27` | What |
|---|---|---|---|
| `flow_of` | `0x0803B120` | `0x0803B120` | the flow held in a stored value, limited to 15..40 |
| `hft_set_commit` | `0x0803B13C` | `0x0803B13C` | entry 3 of the option set of the Mode row: stores the chosen option (HFT is stored as CPAP + mark; EPR, Ramp Time and, where present, KPAP are set to Off) |
| `hft_flow_text` | `0x0803B1BA` | `0x0803B1CE` | entry 25 of the Flow row: draws the value less 100 and holds the value being edited at 115 or more |
| `hft_set_load` | `0x0803B1D4` | `0x0803B1E8` | entry 2 of the option set: shows HFT when the stored Mode is CPAP and the mark is set |
| `hft_on` | `0x0803B216` | `0x0803B22A` | the test used everywhere: stored value >= 100 and Mode = CPAP |
| `hft_header_update_visible` | `0x0803B236` | `0x0803B24A` | entry 12 of the copy made for the "Comfort" header |
| `hft_header_visible` | `0x0803B254` | `0x0803B268` | entry 11 of that copy: not visible in HFT |
| `hft_mode_text` | `0x0803B262` | `0x0803B276` | entry 25 of the Mode row: writes "HFT" in HFT |
| `hft_flow_update_visible` | `0x0803B2A4` | `0x0803B2B8` | entry 12 of the Flow row: visible only in HFT; clears the mark if Mode is no longer CPAP |
| `hft_row_update_visible` | `0x0803B2F4` | `0x0803B308` | entry 12 of the copies made for the rows to hide: calls the entry it replaced, then hides the row in HFT |
| `hft_hook_mode` | `0x0803B320` | `0x0803B334` | hook, creation of the Mode row |
| `hft_hook_mask` | `0x0803B354` | `0x0803B368` | hook, append of the Mask row: appends the Flow row first |
| `hft_hook_accessories` | `0x0803B388` | `0x0803B39C` | hook, append of the "Accessories" header: gives the rows after Mode their hiding method |
| `hft_timer_elapsed` | `0x0803B48C` | `0x0803B4A0` | pointer, timers of the humidifier state machine: 30 min -> 90 min in HFT |
| `hft_cpap_step` | `0x0803B4B8` | `0x0803B4CC` | pointer, pass routine of the CPAP module: the flow servo and the blocked-tube alert |
| `hft_set_vtable` | `0x0803B680` | `0x0803B694` | method table of the option set (2 header words + 14 entries) |
| `hft_mode_vtable` | `0x0803B6C0` | `0x0803B6D4` | method table of the Mode row (2 + 31) |
| `hft_flow_vtable` | `0x0803B744` | `0x0803B758` | method table of the Flow row (2 + 31) |

### 5.1 The Mode page (`hft_hook_mode`, call at `0x08062058`)

The call at `0x08062058` creates the Mode row. It is `bl 0x08065D54` in the base image and
`bl 0x0803C2A4` in v27 (the hook of the APAP F&P package, which chains to the hook of the PCV package
and so on). The patch replaces it by `bl hft_hook_mode`, which calls what was there and then gives the row
and its option set method tables of this package. Those tables are copies of the ones the input image
uses (factory `0x080F370C` and `0x080F5674` in the base; `0x0803D2C0` and `0x0803D280`, the tables of the
APAP F&P package, in v27) with three entries replaced, each of which calls the entry it replaced:

- option set, entry 2 (load): shows HFT when MOP = CPAP and the mark is set;
- option set, entry 3 (store): section 3;
- Mode row, entry 25 (text): writes the name of the mode, through the string of the new option, in the language in use
  (string routine `0x0806D09E`; `0x0806D0CA`, right after it, always gives the English text).

The descriptor of MOP at `0x08008584` gets one more option (12 → 12 + 1 in the base,
14 → 14 + 1 in v27) and its first option string is moved to the new consecutive records at
`0x0803B0A0`. The number of the new option is never stored.

### 5.2 The Flow row (`hft_hook_mask`, call at `0x08062414`)

The call at `0x08062414` appends the Mask row (`bl 0x080FF228`, airbreak's hook, in the base;
`bl 0x0803EC00`, the hook of the PCV package, in v27). `hft_hook_mask` first builds and appends the
Flow row, then calls what was there. The row is an object of the factory class for a variable edited in
place (constructor `0x0806645C`, table `0x080F2BB0`): pressing the dial on the row starts the edit, turning
it changes the value, pressing again stores it, as on the factory EPR Level row. Two entries of its table
are replaced: entry 12 (visible only in HFT) and entry 25 (the row shows the stored value less 100, and
the value being edited is held at 115 or more; the upper limit, 140, is the maximum of the variable).

Three small changes go with it: the descriptor of variable `0x009B` at `0x08005CA0` (name "Flow", 0 to 140,
default 25); one record `{0x7F, 0x01, 0x009B, mode mask 0x00000001}` at the end of airbreak's menu registry
(`0x080637C6` in the base, `0x080637FE` in v27); and the capacity of the list, the immediate of
`movs r2, #n` at `0x08061FBA` (79 → 79 + 1 and 87 → 87 + 1).

### 5.3 Hiding the other rows (`hft_hook_accessories`, call at `0x0806268E`)

The call at `0x0806268E` (`bl 0x08064E8C`, the factory "append to list") appends the "Accessories" heading.
At that point every row of the Therapy and Comfort sections has been appended. `hft_hook_accessories`
walks the rows after the Mode row and gives each one a copy, made in RAM with the firmware's allocator
(`0x08063D5C`), of the method table it has, one copy per different table, with the visibility methods
replaced:

- rows of a variable: entry 12 ("update visible") calls the entry it replaced and then, in HFT, clears the
  "visible" bit of the row (bit 4 of the byte at offset `0x10`);
- the "Comfort" heading (table `0x080F41F4`, text `0x26`): entries 11 and 12, because a heading answers
  "always visible".

The Flow row and the rows of the variables `0x0223`, `0x005A`, `0x005B` and `0x0059` (Climate Ctrl, Tube
Temp in °C and °F, Humidity Level) are left alone. No factory routine and no factory table is modified:
outside HFT every copied method only passes the call on, so **no row disappears in any other mode**.
The copies take about 160 bytes of the C heap each; the pool of menu windows is a different one and the
patch uses two windows of it (the new option and the new row).

### 5.4 The therapy (`hft_cpap_step`, pointer at `0x080F88D8`)

`0x080F88D8` is the pass-routine entry of the method table of the factory CPAP module (`0x080F88C0`); the
factory routine, `0x080A1C0E`, copies the Set Pressure (float therapy variable `0x06`) into the pressure
target of the mode (`0x28`). The pointer is replaced by `hft_cpap_step`, which calls the factory routine
and returns unless HFT is on. In HFT, every pass (20 ms):

```
flow     = total flow measured by the device, float therapy variable 0x03, L/min, limited to 0..300
filtered = first-order smoothing of flow, time constant 1 s
p        = p + 0.15 * (Flow setting - filtered) * dt        (cmH2O; dt in seconds)
           changed by no more than 0.5 cmH2O per second, held between 2.0 and 25.0
variables 0x28 (target of the mode) and 0x2D (therapy pressure) = p
```

The factory code after it is untouched: the final pressure command (`0x080BC992`) starts from variable
`0x2D` and applies its own ceiling.

*Why the therapy pressure is written too.* In the first builds only the target (`0x28`) was written and the
factory ramp (`0x080BB734`) was left to carry it to `0x2D`. In the machine emulator the pressure then
stayed at 3 cmH₂O with the target above it. The cause is in the factory code: in the running mode CPAP,
once the pressure has reached its target, the ramp applies later changes in step with the breathing
(`0x080BBCEC` with helper `0x080BB4F8`): it raises the pressure only while float variable `0x26`, a signal
of the breath analysis, is above zero, and lowers it only while it is not. With no breathing detected the
pressure never rises. With both variables written the factory ramp finds target and pressure equal and
does nothing.

State of the servo, in therapy variables that the running mode CPAP leaves free: the pressure (float
variable `0x21`), the smoothed flow (integer slot `0x41`, holding a float) and a word (integer slot `0x08`:
the mark `0x48`, the count of blocked-tube periods, the time of the last pass). A gap of more than 0.5 s
in the calls, a missing mark or a value out of range starts the servo again at the floor, so every start
of therapy begins at 2 cmH₂O. The KairosPAP package uses the same variables for KPAP in Mode CPAP, which
is why KPAP is set to Off in HFT.

Behaviour at the limits: an open circuit (the flow above the setting whatever the pressure) holds the
pressure at the floor; a cannula too narrow for the flow asked for holds it at 25 cmH₂O with the flow
that passes.

### 5.5 The blocked-tube alert (inside `hft_cpap_step`)

With the pressure at the ceiling (24.95 cmH₂O or more) and the smoothed flow below half the setting, a
counter advances every 1.28 s; at 16 (20 s) the routine calls the factory routine `0x0806A3F8` with 1,
which sets bit 1 of the alert variable `0x0207`. From there on everything is the factory's: therapy stops
and the window "Attention / Tubing blocked, check your tubing / OK" (text 213) is shown. The counter is
cleared whenever the condition does not hold. The factory has a blocked-tube monitor of its own
(condition `0x080E55B4`), which runs in every mode and is not changed; it needs 121 s and does not raise
the alert on the first day of detection.

### 5.6 Drying (`hft_timer_elapsed`, pointer at `0x080F9DCC`)

When therapy stops with a humidifier attached, the factory state machine of the humidifier enters its
cooling state (handler `0x080DABD8`): both heaters at 0, a gentle airflow, until its timer says that
1,800,000 ms (30 minutes) have passed; the number is the literal at `0x080DB024`, its only use in the
image. The handler asks through entry 3 of the timer's method table (`0x080F9DC0`), the pointer at
`0x080F9DCC`, factory routine `0x080EBF3A`. The pointer is replaced by `hft_timer_elapsed`, which changes
a limit of exactly 1,800,000 ms into 5,400,000 ms (90 minutes) when HFT is on, and calls the factory
routine. Every other limit, and every limit outside HFT, is passed unchanged. The heaters are **not**
switched on (the Lumis HFT keeps the tube warm while drying): nothing here drives a heater.

## 6. Numbers of the servo and where they come from

| Number | Value | Source |
|---|---|---|
| Flow range | 15 to 40 L/min | Lumis HFT user's guide |
| Pressure ceiling | 25 cmH₂O | Maximum operating pressure in the specifications of the Lumis HFT |
| Pressure floor | 2 cmH₂O | This patch's choice |
| Gain, speed limit, smoothing | 0.15 cmH₂O/s per L/min; 0.5 cmH₂O/s; 1 s | This patch's choice, tuned on the circuit model of the unit test (an assumption) |
| Blocked tube | ceiling and less than half the flow, 20 s | This patch's choice |
| Drying | 90 min | Lumis HFT user's guide |
| Control principle (blower adjusted on the error between target and measured total flow, pressure limit on top) | — | ResMed patents WO2016145483 / US 12048810, US 12296095, WO 2020/188526 |

That float variable `0x03` is the total flow in L/min comes from the airbreak sources (`flow_raw`); it was
not measured here.

## 7. Rebuilding

```
python src/build_payload.py          # needs arm-none-eabi-gcc on the PATH
```

compiles `src/hft.c` for each variant with the addresses of `src/variants.json`, fills the copied table
words, and compares the result with `payload/hft_code.bin` and with the regions of each `patch.json`.

## 8. Why the other modes are not affected

- The three menu hooks call what the input image had at the call and then only add: tables that pass
  every call on, a row that is invisible outside HFT, visibility methods that call the old ones.
- `hft_cpap_step` is reached only in the running mode CPAP (it is the pass routine of that module). It
  calls the factory routine first and returns at once unless the mark is set and Mode is CPAP. Mode CPAP
  without the mark is the factory CPAP.
- `hft_timer_elapsed` changes one limit, and only when HFT is on.
- Nothing is written in shared factory code: three `bl` instructions, two table pointers, two descriptors,
  one registry record and one immediate are the only bytes changed outside the new area.

## 9. What was tested

### 9.1 Unicorn (`tools/unit_test_hft.py <image>`)

29 checks, all passed on both output images. The routines are run from the image, pass by pass,
against a model of the circuit (the flow through tube and cannula as sqrt(pressure / k); the outlet
pressure following the therapy pressure at 5 cmH₂O/s) **which is an assumption, not a measurement**, and
against a reference model of the routine itself (equal on every pass):

- controls: Mode CPAP without the mark, Mode CPAP with an old value of the variable, mark set with Mode
  AutoSet: the target is what the factory routine left, and the state words and the therapy pressure are
  not touched on any pass;
- Flow 15, 25 and 40 with cannulas of three resistances: the flow settles on the setting, with the
  pressure the model needs (for instance 25 L/min at 7.8 or 18.7 cmH₂O);
- a factory ramp that never raises the therapy pressure: the flow is reached all the same;
- blocked cannula: 0.5 cmH₂O/s up to 25 cmH₂O at 46 s, the alert routine called with 1 at 19.5 s after
  that and again every 20.5 s; a narrow cannula that still passes more than half the flow: 25 cmH₂O and
  no alert; open circuit: the floor;
- change of the setting, restart after a pause, breathing added to the flow (±3 L/min: 0.33 cmH₂O of
  ripple), a state that is not a number, the pass counter wrapping around;
- drying: in HFT the limit 1,800,000 is passed on as 5,400,000 with the same timer and the answer
  returned; every other limit unchanged; in CPAP without the mark and in AutoSet, ASV and iVAPS with it,
  1,800,000 stays.

### 9.2 Machine emulator (the firmware booted, no window)

The output images were run in this project's emulator of the machine (STM32F407 core, display and front
panel; the firmware boots and the dial and keys are driven by a script; frames are saved at chosen
instruction counts). The emulator has no airflow, no humidifier and no heated tube: the measured flow is
always 0, which for HFT is the blocked-tube case. No CPU fault in any of the runs below.

**v29a** (first build, `93dfe1b1...`; the language rows below are from the revised build):

- Mode page: 15 entries, HFT the last one, after PCV (`v29_mode_page_hft_last.png`).
- With HFT chosen the list reads: Home, Therapy, Mode HFT, Flow 25, Accessories, Tube, AB Filter,
  Ext. Humidifier, Target RH (%), Options, Essentials, Leak Alert, SmartStart, Configuration, Language,
  Date, Time, Press. Units, Temp. Units. No Set Pressure, KPAP, Mask, Comfort, Ramp Time or EPR
  (`v29_list_hft_top.png`, `v29_list_hft_accessories.png`).
- Flow: pressing the dial opens the edit in place (`v29_flow_edit_in_place.png`); 26 steps back stop at
  15, which is stored; 40 steps forward stop at 40, which is stored.
- Opening the Mode page again puts the cursor on HFT, marked as the current mode. Choosing CPAP gives
  back the whole CPAP list: Therapy, Mode CPAP, Set Pressure 8.0, KPAP Off, Mask, Comfort, Ramp Time Off,
  EPR Off, Accessories and the rest (`v29_back_to_cpap_list.png`).
- The CPAP list of v29a, walked row by row, compared with the same run on v27: 20 of 22 frames are
  identical byte for byte; the two that differ are frames of the Mode page, which has one more line.
- Therapy in HFT (Flow 25, no flow measured): the therapy screen shows the pressure rising at
  0.5 cmH2O per second (15.5, then 21.5, then 25.0 in frames 12 s apart), staying at 25.0, and about
  20 s later the factory window "Attention / Tubing blocked, check your tubing / OK"
  (`v29_tubing_blocked.png`). At the end of the run therapy is stopped (running mode 0).
- In a test build with the alert brought forward (not the output image), pressing OK on that window
  returned to the Home screen.
- Therapy in HFT for 12 s on the reference build of the emulator, with address counters: the injected
  pass routine ran 598 times, once for each of the 598 passes of the factory CPAP routine; the three menu
  hooks ran once each; the alert routine was not called; target and therapy pressure were equal
  (7.97 cmH2O) and the final command followed (7.96).

**Base + HFT** (first build, `a08eac01...`):

- Mode page: the 12 modes of the base image in their order, then HFT (`base_mode_page_hft_last.png`).
- The HFT list, the Flow edit (stops at 15 and at 40) and the way back to the CPAP list (Set Pressure,
  Mask, Comfort, Ramp Time, EPR, Accessories ...) are as in v29a, without the KPAP row, which this image
  does not have.
- Therapy in HFT for 12 s: the injected routine keeps its state, target and therapy pressure are equal
  (7.97 cmH2O after 12 s, the 0.5 cmH2O per second of the servo), the final command follows.

**Languages** (output images of the revision of 2026-11-23, both variants). The Language page of the emulated
machine offers English, Français, Español and Português. With HFT chosen and each language selected in
turn:

| Language | Mode row | Flow row | Last entry of the Mode page |
|---|---|---|---|
| English | Mode HFT | Flow 25 | HFT |
| Français | Mode HFT | Débit 25 | HFT |
| Español | Modo HFT | Flujo 25 | HFT |
| Português | Modo HFT | Fluxo 25 | HFT |

(`v29_french_list.png`, `v29_spanish_list.png`, `v29_portuguese_list.png`,
`v29_portuguese_mode_page.png`, `base_portuguese_list.png`). German, Italian and Dutch cannot be
selected on this image (the *All languages* package opens them, and its README shows these lists in
them); their texts (Durchfluss, Flusso, Flow; HFT) were read back from the string
tables of the image only.

**What the emulator showed on the way.** A first build wrote only the pressure target; in a run of 100 s
the therapy pressure stayed at 3 cmH2O (section 5.4 explains why). The servo was changed to write the
therapy pressure too, and the run above is the same run on the corrected image.

**Menu memory.** Measured on a test build of this patch on v27: after the HFT list is built, 28 bytes and
3 handles remain free in the pool of menu windows (132 bytes and 5 handles in v27). The pool is almost
full: one more window (52 bytes) does not fit.

Screenshots: `screens/` holds the frames named above, copied from the runs as saved (240 x 320, PNG).

### 9.3 Stack check (`tools/check_stack.py`)

Checks that no region of this patch touches a region of the packages it is stacked on, that no byte lies
in the airbreak-plus area or in the reserved ranges, and that the chained hooks point where expected.
It passes on both variants.

### 9.4 Not proven

- **Anything on a device.** No image of this folder was written to a machine.
- **The flow reading.** That float variable `0x03` is the total flow in L/min was not measured; the
  emulator has no flow sensor. Only a device and a flow meter can tell whether 25 on the menu is 25 L/min.
- **The servo with a real circuit.** Gain, speed and smoothing were tuned on an assumed model of tube and
  cannula. The pressure a given cannula needs for a given flow was not found in the literature.
- **The factory ramp with breathing.** That writing the therapy pressure directly behaves well when the
  factory code does see breathing was tested only in Unicorn, with a model of that code.
- **Drying.** Only the change of the time limit was tested (Unicorn). The cooling state itself never ran:
  the emulator has no humidifier, so the state machine stays in "no humidifier". Whether 90 minutes of
  that airflow dry a tube and a cannula was not tested.
- **The climate rows in HFT** with a heated tube or a humidifier attached were not seen (the emulator has
  neither); the patch leaves those rows to the factory's rule.
- **German, Italian and Dutch on screen.** The emulated machine does not offer them; those texts were
  checked in the string tables of the image only.
- **Stopping and clearing the alert on the output image.** The window and the stop of therapy were seen on
  the output image; pressing OK was seen on the test build only.

## 10. Differences from the Lumis HFT, and limits

- The Lumis HFT does not run without a humidifier or heated tube. This patch does not require them; the
  climate rows only appear when they are attached, as in the other modes.
- Drying is by airflow only: the heaters stay off.
- During therapy the factory screen still shows the row "Pressure" with the Set Pressure of Mode CPAP,
  which means nothing in HFT; the number in the ring is the pressure being delivered. The flow is not
  shown.
- The night is recorded as Mode CPAP, with the pressure the servo delivered.
- Alerts are the factory's. The factory leak and disconnection monitors keep running; how they react to
  an open cannula at these flows was not examined.
- A CPAP blower with this patch has none of the alarms of a high flow device beyond the two messages
  above, and no oxygen control.

## 11. Sources

ResMed, *Lumis HFT user guide* (flow range, maximum operating pressure, blocked-tube message, drying
mode, the word for "Flow" in each language); ResMed patents WO2016145483 / US 12048810, US 12296095 and
WO 2020/188526 (flow control with a pressure limit); BMC R series / Lumiar R-30V leaflet (HF mode, 10 to
60 L/min); bench papers on the pressure generated by nasal high flow (the pressure rises with the flow
and with the size of the cannula); airbreak and airbreak-plus sources (therapy variables).
