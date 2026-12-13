# Roof 12cmH₂O for AutoSet For Her (SX567-0401)

This patch adds one On/Off setting, **Roof 12cmH₂O**, to the clinical Settings list of the
AutoSet For Her mode, between **Min Pressure** and **Mask**.

- **On** (default): factory behaviour. The pressure response to obstructive apnoeas stops at
  12 cmH₂O.
- **Off**: the response to obstructive apnoeas may go up to 20 cmH₂O, as in the standard AutoSet
  mode.

The responses to snore and to flow limitation are not changed (they already work up to
20 cmH₂O), and neither are the other AutoSet For Her differences (response gains, minimum
pressure handling).

The label follows the pressure unit: **Roof 12cmH₂O** while *Press. Units* is cmH2O, **Roof 12hPa**
while it is hPa, in the list and in the title of the option page. Options and function are the same
in both.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`).

Nothing here writes to a device. The tools only produce files.

There are three variants of the same patch, for three input images:

| Folder | Input → output | ASV (SHA-1 in → out) | ForHer (SHA-1 in → out) |
|---|---|---|---|
| `.` | base → base + Roof (`…-0401-Roof12.bin`) | `60d7846b…` → `4f5b9cc8a90b37cb7b0e34eac8e15160a6418af6` | `9b102de9…` → `0fa1a26080df7629eb7da6a744f21a06edcc1799` |
| `from_v15/` | v15 → v16 (`…_v16_…_LearnTargets_Roof12.bin`) | `b46cc8bf…` → `da38e7a0281c6b56706f9e1e447e4311e266c811` | `593e1a14…` → `2e76ea92c9e6fe685d0a6a368fb37b8fe1b8597d` |
| `from_v16_relocated/` | relocated v16 → v17 (`…_v17_…_LearnTargets_Roof12.bin`) | `644a5f03…` → `6bb91646eeddb56b33d0dcc0d3fd3d8cd1347617` | `6e888e66…` → `8b6149df5058c1e0162b60783031f44db39349f9` |

The base images are the outputs of the *Base iVAPS+AutoEPAP* package. v15 is the Learn Targets
image on the first layout (its packages are in `Fase1/Patches/_previous_build_v14_v15/`); the
relocated v16 is the output of the current *Learn Targets* package. This file describes the base
variant; section 11 lists what differs in the other two.

## Input images and credit (added 2026-12-12)

The variant `.` of this patch starts from the base image of this collection, not from a factory image, and
`apply_patch.py` refuses any input whose SHA-1 is not the expected one. From a factory image the path is:

| Step | Model | SHA-1 |
|---|---|---|
| factory SX567-0401 image (not distributed here) | | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* | ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | ASV | `4f5b9cc8a90b37cb7b0e34eac8e15160a6418af6` |
| + package *Base iVAPS+AutoEPAP* | ForHer | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| + this patch, variant `.` | ForHer | `0fa1a26080df7629eb7da6a744f21a06edcc1799` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the airbreak-plus option set that produces it. This patch
was built and checked on that base (the sites it shares with the base are listed by `tools/check_stack.py`
where the package has that tool); a factory image patched with a smaller airbreak-plus option set was not tried.
Nothing else of this package changed on this date.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 23 regions (467 bytes) with the bytes before and after, per model |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/roof_code.bin` | 88 bytes of code injected at `0x0805FB54` |
| `payload/roof_label.bin` | 36 bytes of code injected at `0x0809990E` |
| `payload/roof_glyph.bin` | 42 bytes of glyph data injected at `0x0803FEEC` |
| `payload/roof.lst`, `payload/roof.sym` | Disassembly and symbol map of the payload |
| `src/roof.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload for the three variants and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pairs |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_ceiling.py` | Runs the patched ceiling code of an image in Unicorn (section 8.2) |
| `tools/unit_test_label.py` | Runs the two label hooks of an image in Unicorn (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8 |
| `from_v15/`, `from_v16_relocated/` | The other two variants: `patch.json`, `apply_patch.py`, `payload/` (section 11) |
| `_previous_build_payload_in_airbreak_area/` | The first build of this patch (section 12) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool refuses to write unless the input has a known SHA-1, every patched site holds exactly the
expected bytes and the result has the expected SHA-1. The three block checksums are recomputed.
For the other variants run the `apply_patch.py` inside their folders.

## 3. Background: where the factory firmware limits the apnoea response

All addresses are for SX567-0401. The names of the firmware functions come from airbreak's
`patches/s10_0401_stubs.S` where one exists; the others are this project's.

**The apnoea handler, `0x080B96F4`.** When an apnoea ends, this function decides whether to raise
the pressure. It reads the apnoea duration counter (therapy integer variable `0x21`) and two
flags (`0x0A` and `0x26`):

- duration below 1000 ticks (10 s at 100 Hz): no increase (`0x080B9840`);
- flag `0x0A` set and flag `0x26` not set (the airway was open): no increase;
- flag `0x0A` clear and current pressure at or above 10.0 cmH₂O: no increase;
- otherwise: `bl 0x080B98D4` at `0x080B982C`, the pressure response to an obstructive apnoea.

It then clears the duration counter. `0x080B982C` is the only call to `0x080B98D4` in the image.

**The response, `0x080B98D4`.** It computes the increase from the duration and the current
pressure, then limits the resulting pressure to a ceiling. The ceiling is chosen here:

```
080B9A16  9f ed 68 0a  vldr      s0, [pc, #0x1a0]     ; 0.0
080B9A1A  03 98        ldr       r0, [sp, #0xc]       ; pointer to therapy integer variable 0x0C
080B9A1C  00 68        ldr       r0, [r0]
080B9A1E  01 28        cmp       r0, #1
080B9A20  12 bf        itee      ne
080B9A22  b0 ee 49 8a  vmov.f32  s16, s18             ; variable != 1: ceiling = 20.0
080B9A26  f2 ee 08 0a  vmov.f32  s1, #1.200000e+01    ; variable == 1: ceiling = s0 + 12.0
080B9A2A  30 ee 20 8a  vadd.f32  s16, s0, s1
080B9A2E  0a 98        ldr       r0, [sp, #0x28]
```

`s18` holds 20.0. `s0` is 0.0, or half of therapy float variable `0x0B` when integer variable
`0x70` equals 2. After this the ceiling is further limited by float variable 9, and the increase
is cut so that the pressure does not pass the ceiling.

**Therapy integer variable `0x0C`** (RAM `0x2000E780`) is the AutoSet For Her flag. Ten places in
the therapy code read it; this is the only one that turns it into a 12.0 ceiling. In the emulator
it reads 1 with therapy running in AutoSet For Her (section 8.1). The code that writes it was not
located.

Snore and flow limitation are handled by other functions and do not pass through `0x080B98D4`.

**The name of a list item.** Every item bound to a variable draws its name with the method at
`0x0806E620`: it builds a handler for the variable, calls `0x08066C6E` to get the name string id
of that variable, and draws that string. `0x08066C6E` is called from eight places in the image.

**The title of an option page.** Pressing the dial on an option item opens a page whose first row is
a heading with the name of the variable. Headings are drawn by the routine at `0x0806E87A`, which
takes the string id from the heading itself (offset 8). The page and its heading are built once,
when the menus are created, so the id stored there does not change afterwards.

## 4. What the patched firmware does

- **The item.** In AutoSet For Her the Settings list reads: Mode, Max Pressure, Min Pressure,
  **Roof 12cmH₂O**, Mask, … The item is an ordinary option item: press the dial, turn to choose
  On or Off, press to confirm.
- **Only in AutoSet For Her.** In every other mode the item is hidden and the list is the one the
  input image shows.
- **Label by pressure unit and by language.** On/Off are the factory strings.

  | Language | Press. Units = cmH2O | Press. Units = hPa | Off / On |
  |---|---|---|---|
  | English | Roof 12cmH₂O | Roof 12hPa | Off / On |
  | Français | Toit 12cmH₂O | Toit 12hPa | Off / On |
  | Deutsch | Dach 12cmH₂O | Dach 12hPa | Aus / Ein |
  | Italiano | Tetto 12cmH₂O | Tetto 12hPa | Off / On |
  | Español | Techo 12cmH₂O | Techo 12hPa | Apag / Ence |
  | Português | Teto 12cmH₂O | Teto 12hPa | Desl / Lig |
  | Nederlands | Dak 12cmH₂O | Dak 12hPa | Uit / Aan |

  The Language list of these images offers English, Français, Español and Português: the
  enabled-language set (variable `LNC`) defaults to `0xA3`, while the image carries seven languages
  (allowed set `0x1AF`). The German, Italian and Dutch labels are stored and are used if those
  languages are enabled; the patch does not change which languages can be selected.

- **The subscript.** The factory font has no `₂` (the factory unit string is plain `cmH2O`). The
  patch adds that one glyph to the menu font.
- **Storage.** The setting is the reclaimed reminder variable `RPF` (variable id `0x0238`). It
  belongs to the custom-settings storage group of the base image (`CSG`), so it is saved like the
  other custom settings. Its default is On. There is one setting; the two labels are two names of it.
- **Effect.** With the setting On the code above behaves as before. With the setting Off the
  For Her flag is reported as 0 at that one place, so the ceiling is 20.0.

## 5. Changes to the image

23 regions. `old` and `new` are the same in both models.

| Address | Bytes | Region | Before | After |
|---|---|---|---|---|
| `0x080088E6` | 2 | `var_name_string` | `de00` | `b800` |
| `0x080088F0` | 2 | `var_option_strings` | `de00` | `3e01` |
| `0x08021B4C` | 28 | `string_184_pointers` | `74bd0108acbd0108f0bd010818be010860be0108a0be0108d8be0108` | `71ff030862ff030853ff030843ff030833ff030824ff030816ff0308` |
| `0x08021B68` | 28 | `string_185_pointers` | `18bf010854bf01089cbf0108c4bf010808c0010854c001089cc00108` | `e1fe0308d6fe0308cbfe0308bffe0308b3fe0308a8fe03089efe0308` |
| `0x0803FE9E` | 78 | `string_185_text` | `ff` × 78 | `UTF-8 text / section 5.2` |
| `0x0803FEEC` | 42 | `payload_glyph` | `ff` × 42 | `payload/roof_glyph.bin` |
| `0x0803FF16` | 106 | `string_184_text` | `ff` × 106 | `UTF-8 text / section 5.2` |
| `0x0805FB54` | 88 | `payload_code` | `ff` × 88 | `payload/roof_code.bin` |
| `0x08060D2C` | 4 | `font_chain_link` | `00000000` | `ecfe0308` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `50` |
| `0x08062414` | 4 | `hook_mask_item` | `9cf008ff` | `fdf79efb` |
| `0x080637C6` | 8 | `menu_registry_record` | `ffffffffffffffff` | `7f00380200080000` |
| `0x0806462A` | 4 | `name_site_1` | `02f020fb` | `35f07ef9` |
| `0x08067A6C` | 4 | `name_site_2` | `fff7fff8` | `31f05dff` |
| `0x08067F4A` | 4 | `name_site_3` | `fef790fe` | `31f0eefc` |
| `0x08067FA6` | 4 | `name_site_4` | `fef762fe` | `31f0c0fc` |
| `0x0806810A` | 4 | `name_site_5` | `fef7b0fd` | `31f00efc` |
| `0x08068142` | 4 | `name_site_6` | `fef794fd` | `31f0f2fb` |
| `0x0806849C` | 4 | `name_site_7` | `fef7e7fb` | `31f045fa` |
| `0x0806E666` | 4 | `name_site_8` | `f8f702fb` | `2bf060f9` |
| `0x0806E8BA` | 4 | `hook_title_id` | `b4f90810` | `f1f770f9` |
| `0x0809990E` | 36 | `payload_label` | `ff` × 36 | `payload/roof_label.bin` |
| `0x080B9A1A` | 4 | `hook_apnea_ceiling` | `03980068` | `a6f7aef8` |

### 5.1 `0x080088E6`, `0x080088F0` — the variable

`RPF` is one of the reminder option variables that the base image reclaims and leaves unused. Its
20-byte descriptor is at `0x080088E0`:

```
before  07 00 00 00 08 01 de 00 01 02 00 00 03 00 00 00 de 00 00 00
after   07 00 00 00 08 01 b8 00 01 02 00 00 03 00 00 00 3e 01 00 00
```

Offset 6 is the name string (222, the empty string, becomes 184). Offset `0x10` is the first
option string (222 becomes 318; strings 318 and 319 are Off and On). The other fields are kept:
flags `0x0007`, storage dependency `0x0108`, default 1, two options, both allowed.

### 5.2 `0x08021B4C` … `0x0803FF16` — the two labels

Strings 184 and 185 were the reminder messages "It's time to replace your tubing…" and "It's time
to replace your water tub…". Reminders are disabled in the base image, the base already reuses
strings 72 and 183 of the same family, and no variable descriptor or message table of the base
refers to 184 or 185. String 184 becomes the cmH2O label and string 185 the hPa label.

Each string has seven language pointers in the raw string table (entries 2079–2085 for string 184,
2086–2092 for string 185). They now point to new NUL-terminated UTF-8 strings written into erased
flash at the end of the configuration block:

| Language | String 184: pointer at → text at | String 185: pointer at → text at |
|---|---|---|
| English | `0x08021B4C` → `0x0803FF71` | `0x08021B68` → `0x0803FEE1` |
| Français | `0x08021B50` → `0x0803FF62` | `0x08021B6C` → `0x0803FED6` |
| Deutsch | `0x08021B54` → `0x0803FF53` | `0x08021B70` → `0x0803FECB` |
| Italiano | `0x08021B58` → `0x0803FF43` | `0x08021B74` → `0x0803FEBF` |
| Español | `0x08021B5C` → `0x0803FF33` | `0x08021B78` → `0x0803FEB3` |
| Português | `0x08021B60` → `0x0803FF24` | `0x08021B7C` → `0x0803FEA8` |
| Nederlands | `0x08021B64` → `0x0803FF16` | `0x08021B80` → `0x0803FE9E` |

`₂` is U+2082, three bytes in UTF-8 (`e2 82 82`). The string records at `0x08004820` and
`0x08004828` already declare maximum lengths of 67 and 72, so they are not changed. The old message
texts stay in flash, unreferenced.

### 5.3 `0x08060D2C`, `0x0803FEEC` — the glyph

The menu font (structure at `0x08060DB4`: 22 lines high, 1 bit per pixel) is a chain of character
ranges, each `{first, last, character table, next}`. The last range, at `0x08060D24`, is the single
character U+2116 and its `next` pointer is null:

```
before  16 21 16 21 1c 0d 06 08 00 00 00 00
after   16 21 16 21 1c 0d 06 08 ec fe 03 08
```

It now points to `roof_sub2_node` at `0x0803FEEC`: a range holding U+2082 alone, with an
8-pixel-wide glyph drawn on lines 13 to 20 (capitals use lines 4 to 17). The 42 bytes of glyph data
sit in erased configuration-block flash between the two label texts. airbreak-plus allocates that
part of the block dynamically (it searches backwards for erased bytes), so it holds no fixed slots.

### 5.4 `0x08061FBA` — list capacity

```
08061FBA  4f 22        movs      r2, #0x4f
08061FBA  50 22        movs      r2, #0x50
```

The Settings list is created with a fixed capacity; the append routine reports an error on a full
list. The base uses 79. On the base images 78 slots are in use, on the Learn Targets images all 79,
so the capacity goes to 80.

### 5.5 `0x08062414` — the menu hook

```
08062410  01 00        movs      r1, r0               ; r1 = the Mask item
08062412  20 00        movs      r0, r4               ; r0 = the Settings list
08062414  9c f0 08 ff  bl        #0x80ff228           ; before: airbreak's therapy-section hook
08062414  fd f7 9e fb  bl        #0x805fb54           ; after:  roof_menu_hook
```

This is the call that appends the Mask item. In the base image it already goes to airbreak's
`custom_menu_hook_therapy` (`0x080FF228`), which appends Mask and then the custom therapy items.
`roof_menu_hook` appends the Roof item and then jumps to `0x080FF228` with the same arguments, so
everything that followed still happens, one position later.

### 5.6 `0x080637C6` — the menu registry

airbreak's custom-menu registry starts at `0x0806377E` and holds 8-byte records
`{container, flags, item id, mode mask}`. Its terminator was at `0x080637C6`, followed by erased
flash. The new record takes that place and the next erased record becomes the terminator:

```
before  ff ff ff ff ff ff ff ff
after   7f 00 38 02 00 08 00 00
```

Container `0x7F` matches no menu section, so the framework does not append the item by itself.
Flags 0 mean an option item, `0x0238` is the variable, and mode mask `0x00000800` is bit 11, the
AutoSet For Her mode. The framework's mode-change handler walks every record and sets the
variable's visibility from this mask; that is what hides the item in the other modes.

### 5.7 `0x080B9A1A` — the ceiling hook

```
080B9A1A  03 98        ldr       r0, [sp, #0xc]       ; before
080B9A1C  00 68        ldr       r0, [r0]
080B9A1A  a6 f7 ae f8  bl        #0x805fb7a           ; after: roof_ceiling_hook
```

The two instructions that load the For Her flag become one call. `roof_ceiling_hook` returns the
flag in `r0`, so the `cmp r0, #1` that follows is unchanged. Only the caller is changed; the
variable, its other nine readers and the shared variable functions are untouched.

### 5.8 The eight name sites — the label by unit

```
0806E666  f8 f7 02 fb  bl        #0x8066c6e           ; before: name string id of the variable
0806E666  2b f0 60 f9  bl        #0x809992a           ; after:  roof_label_id_hook
```

`0x08066C6E` returns the name string id of the variable a handler is bound to. Each of its eight
callers (`0x0806462A`, `0x08067A6C`, `0x08067F4A`, `0x08067FA6`, `0x0806810A`, `0x08068142`,
`0x0806849C`, `0x0806E666`) now calls `roof_label_id_hook` instead. The hook calls `0x08066C6E`
itself and passes the result through `roof_pick`: ids 184 and 185 become 185 while *Press. Units*
(variable `0x028C`: 0 = cmH2O, 1 = hPa) is hPa and 184 otherwise; any other id is returned as it is. `0x0806E666` is the site in the item-name method described in
section 3; the other seven are the remaining callers, so that every place that shows the name of a
variable gives the same answer. `0x08066C6E` itself is not modified, and no other name changes:
only ids 184 and 185 are ever replaced.

### 5.9 `0x0806E8BA` — the title of the option page

```
0806E8BA  b4 f9 08 10  ldrsh.w   r1, [r4, #8]         ; before: the string id kept in the heading
0806E8BA  f1 f7 70 f9  bl        #0x805fb9e           ; after:  roof_title_id_hook
0806E8BE  20 46        mov       r0, r4
0806E8C0  bd e8 38 40  pop.w     {r3, r4, r5, lr}
0806E8C4  00 22        movs      r2, #0
0806E8C6  ff f7 aa bd  b.w       #0x806e41e           ; draw the string
```

This is the end of the heading draw routine (`0x0806E87A`). The instruction that loads the string
id of the heading becomes a call that returns `roof_pick` of that id in `r1`. For every heading
other than the title of the Roof page the result is the id that was stored, so section headings
and other page titles are drawn as before. `lr` is restored by the `pop.w` that follows.

## 6. The payload

166 bytes in three pieces, all outside the airbreak-plus payload area. Source: `src/roof.c`.

- **Code A, 88 bytes at `0x0805FB54`** (`roof_menu_hook`, `roof_ceiling_hook`, `roof_title_id_hook`):
  erased flash in font storage released by the base image; it fills the 88 bytes between the relocated menu blocks of the
  *Full iVAPS+AutoEPAP* package (`0x0805F770`–`0x0805FB53`) and the character table of the menu
  font at `0x0805FBAC`.
- **Code B, 36 bytes at `0x0809990E`** (`roof_pick`, `roof_label_id_hook`): in the 46 erased bytes after the blocks
  of the same package at `0x080998CC`–`0x0809990D`, at the end of another released range.
- **Glyph data, 42 bytes at `0x0803FEEC`.** See 5.3.

Both code ranges are inside the ranges that `Fase1/Patches/airbreak-plus_code_caves_0401.diff`
removes from the airbreak-plus patcher's list.

### 6.1 Layout

| Address | Size | Symbol | Content |
|---|---|---|---|
| `0x0805FB54` | 38 | `roof_menu_hook` | code |
| `0x0805FB7A` | 36 | `roof_ceiling_hook` | code |
| `0x0805FB9E` | 14 | `roof_title_id_hook` | code |
| `0x0809990E` | 28 | `roof_pick` | code |
| `0x0809992A` | 8 | `roof_label_id_hook` | code |
| `0x0803FEEC` | 12 | `roof_sub2_node` | font range `{0x2082, 0x2082, roof_sub2_char, 0}` |
| `0x0803FEF8` | 8 | `roof_sub2_char` | character `{width 8, advance 8, 1 byte per line, bitmap}` |
| `0x0803FF00` | 22 | `roof_sub2_bits` | bitmap, one byte per line |

### 6.2 `roof_menu_hook`

```
0805FB54  38 b5        push      {r3, r4, r5, lr}
0805FB56  04 46        mov       r4, r0               ; list
0805FB58  0d 46        mov       r5, r1               ; Mask item
0805FB5A  4f f4 0e 70  mov.w     r0, #0x238
0805FB5E  00 21        movs      r1, #0
0805FB60  06 f0 f8 f8  bl        #0x8065d54           ; create the option item of variable 0x238
0805FB64  01 46        mov       r1, r0
0805FB66  10 b1        cbz       r0, #0x805fb6e
0805FB68  20 46        mov       r0, r4
0805FB6A  05 f0 8f f9  bl        #0x8064e8c           ; append it to the list
0805FB6E  29 46        mov       r1, r5
0805FB70  20 46        mov       r0, r4
0805FB72  bd e8 38 40  pop.w     {r3, r4, r5, lr}
0805FB76  9f f0 57 bb  b.w       #0x80ff228           ; previous target of the hooked call
```

### 6.3 `roof_ceiling_hook`

```
0805FB7A  03 98        ldr       r0, [sp, #0xc]       ; the caller's frame: sp is unchanged by bl
0805FB7C  00 68        ldr       r0, [r0]             ; the For Her flag
0805FB7E  01 28        cmp       r0, #1
0805FB80  0c d1        bne       #0x805fb9c           ; not For Her: return the flag as it is
0805FB82  10 b5        push      {r4, lr}
0805FB84  2d ed 02 0b  vpush     {d0}                 ; s0 is a live operand of the caller
0805FB88  40 f2 38 20  movw      r0, #0x238
0805FB8C  07 f0 1b fa  bl        #0x8066fc6           ; read the setting
0805FB90  bd ec 02 0b  vpop      {d0}
0805FB94  00 28        cmp       r0, #0
0805FB96  18 bf        it        ne
0805FB98  01 20        movs      r0, #1               ; On: 1.  Off: 0
0805FB9A  10 bd        pop       {r4, pc}
0805FB9C  70 47        bx        lr
```

`lr` of the caller is free at this point: the function saved it on entry and makes calls before and
after. `r1`–`r3` and `r12` are not live across the replaced instructions. The stack stays 8-byte
aligned (16 bytes pushed).

### 6.4 `roof_pick` and `roof_label_id_hook`

```
0809990E  10 b5        push      {r4, lr}             ; roof_pick: r0 = a string id
08099910  b8 28        cmp       r0, #0xb8            ; 184, the cmH2O label?
08099912  01 d0        beq       #0x8099918
08099914  b9 28        cmp       r0, #0xb9            ; 185, the hPa label?
08099916  07 d1        bne       #0x8099928           ; neither: return it unchanged
08099918  40 f2 8c 20  movw      r0, #0x28c
0809991C  cd f7 53 fb  bl        #0x8066fc6           ; read Press. Units
08099920  00 28        cmp       r0, #0
08099922  14 bf        ite       ne
08099924  b9 20        movs      r0, #0xb9            ; hPa: 185
08099926  b8 20        movs      r0, #0xb8            ; cmH2O: 184
08099928  10 bd        pop       {r4, pc}
0809992A  10 b5        push      {r4, lr}             ; roof_label_id_hook: r0 = handler
0809992C  cd f7 9f f9  bl        #0x8066c6e           ; the factory routine: name string id
08099930  ee e7        b         #0x8099910           ; continue in roof_pick
```

### 6.4.1 `roof_title_id_hook`

```
0805FB9E  10 b5        push      {r4, lr}
0805FBA0  b4 f9 08 00  ldrsh.w   r0, [r4, #8]         ; the string id kept in the heading
0805FBA4  39 f0 b3 fe  bl        #0x809990e           ; roof_pick
0805FBA8  01 46        mov       r1, r0               ; the caller expects it in r1
0805FBAA  10 bd        pop       {r4, pc}
```

### 6.5 Firmware functions called

| Address | Name | Use |
|---|---|---|
| `0x08065D54` | `menu_create_text_or_float` | creates the list item of an option variable |
| `0x08064E8C` | `scrollbar_add_item` | appends an item to a list |
| `0x08066FC6` | `variable_get_by_id` | reads a variable; airbreak's Auto EPAP payload calls it from therapy code too |
| `0x08066C6E` | `string_get_id_from_callback` | name string id of the variable of a handler |
| `0x080FF228` | `custom_menu_hook_therapy` | previous target of the hooked call (base images) |

### 6.6 The glyph

```
line 13  0x3C  ..####..
line 14  0x66  .##..##.
line 15  0x06  .....##.
line 16  0x0C  ....##..
line 17  0x18  ...##...
line 18  0x30  ..##....
line 19  0x7E  .######.
line 20  0x7E  .######.
```

## 7. Checksums

Each of the three blocks ends with a big-endian CRC-16/CCITT-FALSE of the rest of the block.
`apply_patch.py` recomputes them.

| Block | Checksum at | ASV | ForHer |
|---|---|---|---|
| `0x08000000`–`0x08003FFF` | `0x08003FFE` | `4fc7` (unchanged) | `4fc7` (unchanged) |
| `0x08004000`–`0x0803FFFF` | `0x0803FFFE` | `dbb8` → `90b0` | `eadd` → `a1d5` |
| `0x08040000`–`0x080FFFFF` | `0x080FFFFE` | `54fa` → `d5b1` | `54fa` → `d5b1` |

454 bytes differ between input and output in each model, 4 of them checksum bytes. No byte differs
in `0x080FCF98`–`0x080FFFFD`.

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

Four builds of this patch were tested. They share the source of the menu and ceiling hooks and all
changes to factory data; they differ in where the payload is loaded and in the label hooks:

- **first build**: payload at `0x080FDB80` (inside the airbreak-plus area), no label hook;
- **second build**: payload at the addresses of this folder, no label hook;
- **third build**: the second build plus the label by pressure unit in the list (the eight name
  sites), without the page-title hook;
- **this build**: the third build plus the page-title hook.

### 8.1 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses. All runs listed ended without a fault.

| Build | Image | Mode | Result |
|---|---|---|---|
| — | ForHer base, unpatched | AutoSet For Her | reference: Mode, Max Pressure, Min Pressure, Mask (`screens/00`) |
| first | ForHer base + patch | AutoSet For Her | Mode, Max Pressure, Min Pressure, **Roof 12cmH₂O On**, Mask (`screens/01`) |
| first | v15 ForHer + patch | AutoSet For Her | the same list, subscript drawn (`screens/02`) |
| first | v15 ForHer + patch | APAP | Mode, Max Pressure, Min Pressure, Mask: no Roof item (`screens/03`) |
| first | ASV base + patch | ASV | Mode, EPAP, Min PS, Max PS, Mask: no Roof item (`screens/04`) |
| first | v15 ForHer + patch | AutoSet For Her | pressing the dial on the item opens the option page "Roof 12cmH₂O" with Off and On (`screens/05`); after choosing Off the list shows **Roof 12cmH₂O Off** (`screens/06`) |
| first | v15 ASV + patch | iVAPS | …, Cycle, Mask, Learn Targets, Comfort: the v15 list, no Roof item (`screens/07`) |
| first | v15 ForHer + patch | AutoSet For Her, Português | Pressão Mín, **Teto 12cmH₂O Lig**, Máscara (`screens/08`) |
| first | v15 ForHer + patch | AutoSet For Her, Français | Pression min., **Toit 12cmH₂O On**, Masque (`screens/09`) |
| first | v15 ForHer + patch | AutoSet For Her, Español | Presión mín, **Techo 12cmH₂O Ence**, Masc (`screens/10`) |
| second | ForHer base + patch | AutoSet For Her | item chosen Off: **Roof 12cmH₂O Off** between Min Pressure and Mask (`screens/12`) |
| second | ForHer base + patch | AutoSet For Her, Português | Pressão Mín, **Teto 12cmH₂O Lig**, Máscara (`screens/13`) |
| second | ASV base + patch | ASV | Mode, EPAP, Min PS, Max PS, Mask: no Roof item (`screens/14`) |
| third | v17 ForHer | AutoSet For Her, Press. Units = cmH2O | option page titled "Roof 12cmH₂O" (`screens/15`); after choosing Off the list shows **Roof 12cmH₂O Off** (`screens/16`) |
| third | v17 ForHer | AutoSet For Her, Press. Units set to hPa | Press. Units shows hPa (`screens/17`); the list shows Min Pressure, **Roof 12hPa On**, Mask (`screens/18`) |
| third | v17 ASV | iVAPS | …, Cycle, Mask, Learn Targets, Comfort: no Roof item (`screens/19`) |
| third | v17 ForHer | AutoSet For Her, Press. Units set to hPa | the option page is still titled "Roof 12cmH₂O" (`screens/20`): the reason for the page-title hook |
| this | ForHer base + patch | AutoSet For Her, Press. Units set to hPa | the list shows **Roof 12hPa On** (`screens/25`); the option page is titled "Roof 12hPa" (`screens/21`); after choosing Off the list shows **Roof 12hPa Off** (`screens/22`) |
| this | v16 ForHer | AutoSet For Her, Press. Units set to hPa | option page titled "Roof 12hPa" (`screens/23`) |
| this | v17 ForHer | AutoSet For Her, Press. Units set to hPa | option page titled "Roof 12hPa" (`screens/24`) |

The Language list shows four entries (`screens/11`), so the German, Italian and Dutch labels were
not seen on screen; exporting strings 184 and 185 from the output images with airbreak's
`as10_languages.py` returns all seven labels of each.

RAM `0x2000E780` (therapy integer variable `0x0C`), read at the end of a run:

| Build | Image | State | Value |
|---|---|---|---|
| first | v15 ForHer + patch | therapy running in AutoSet For Her | 1 |
| second | ForHer base + patch | therapy running in AutoSet For Her | 1 |
| third | v17 ForHer | therapy running in AutoSet For Her | 1 |
| first | v15 ASV + patch | therapy running in ASV | 0 |
| — | ForHer base | therapy not started (AutoSet For Her, APAP) | 0 |

The apnoea handler itself does not run in the emulator: there is no simulated breathing, and the
call at `0x080B982C` was executed 0 times in 16 s of emulated therapy. The effect of the setting
on the ceiling was therefore tested as a unit, below.

### 8.2 Unit test of the ceiling (`tools/unit_test_ceiling.py`)

The test loads an image in Unicorn and executes the real instructions from `0x080B9A1A` to
`0x080B9A2E`. The firmware's variable reader is replaced by a stub that returns the chosen setting
and deliberately overwrites `s0`, `s1`, `r1`–`r3` and `r12`.

| Image | For Her flag | Setting | Ceiling |
|---|---|---|---|
| unpatched (ForHer base, v15 ASV) | 1 | — | 12.0 |
| unpatched | 0 | — | 20.0 |
| patched (the six outputs of this build) | 1 | On | 12.0 |
| patched | 1 | Off | 20.0 |
| patched | 0 | On or Off | 20.0, setting not read |

With `s0` = 1.5 the For Her ceiling is 13.5 in every image where it is 12.0 above, which shows the
operand survives the call. The stack pointer is the same before and after. Seven cases per image,
all pass.

### 8.3 Unit test of the label hooks (`tools/unit_test_label.py`)

For each of the six outputs of this build the test first checks that the eight name sites call one
and the same routine. It then executes that routine in Unicorn (item name), and the real instruction
at `0x0806E8BA` with a heading that holds the chosen id (page title). `0x08066C6E` and the variable
reader are replaced by stubs.

| String id | Press. Units | Result | Press. Units read |
|---|---|---|---|
| 184 or 185 | cmH2O (0) | 184 | yes |
| 184 or 185 | hPa (1) | 185 | yes |
| 184 | 3 (not a valid option) | 185 | yes |
| 19, 72, 186, 0, and −1 for the title | any | unchanged | no |

`r4` and the stack pointer are the same before and after. In an unpatched image the title id is
returned unchanged for all of these. 21 cases per patched image, all pass.

### 8.4 Package checks

- `apply_patch.py` of each variant applied to both inputs gives the recorded SHA-1; `--revert`
  gives the inputs back.
- `src/build_payload.py` rebuilds the payload of the three variants byte for byte and recomputes
  the eleven hook instructions and the font pointer of each.
- `Fase1/Patches/check_coexistence.py` reports this package as applying to the base image with no
  region over an injected block of the chain, and passes.

### 8.5 Not tested

- A real obstructive apnoea, and therefore the pressure actually reached with the setting Off.
- Whether the setting survives a power cycle (it uses the same storage group as the other custom
  settings of the base image; the emulator keeps no EEPROM between runs).
- The clinical effect of a 20 cmH₂O ceiling in this mode.

## 9. Notes

- With the setting Off only the ceiling changes. The slower response gains of AutoSet For Her
  (selected by the same flag at `0x080B993E`) stay as they are.
- The ceiling is also limited by therapy float variable 9 after the patched code, as in the
  factory firmware, so the response never passes that limit either.
- The number in the label does not change with the unit: it reads 12 in both. 12 cmH₂O is about
  11.8 hPa.
- The glyph is added to the 22-line menu font only. The label is not used on any other screen.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (built and checked with GCC 12.2). It compiles
`src/roof.c` with the code at `0x0805FB54` and `0x0809990E` and the glyph data at `0x0803FEEC`,
the firmware functions as absolute symbols, once for each variant, compares the results with the
stored payload files and checks the hook bytes in each `patch.json`.

## 11. The other two variants

Same 23 regions, same addresses, same new bytes except inside `payload/roof_code.bin`. What
differs is the input image and therefore the bytes found at `0x08062414`:

| Variant | `0x08062414` before | Previous target | `roof_menu_hook` ends with |
|---|---|---|---|
| `.` (base) | `9c f0 08 ff` | `0x080FF228`, airbreak's therapy-section hook | `b.w 0x080FF228` |
| `from_v15/` | `9b f0 cc fa` | `0x080FD9B0`, `lt_hook_mask` (first layout) | `b.w 0x080FD9B0` |
| `from_v16_relocated/` | `f5 f7 70 fd` | `0x08057EF8`, `lt_hook_mask` (relocated layout) | `b.w 0x08057EF8` |

In the Learn Targets images `lt_hook_mask` appends Mask and then the Learn Targets item, so the
Roof item is appended first and the rest follows as before. The three `roof_code.bin` files differ
in those 4 bytes of the final branch.

Checksums of the outputs (configuration block, code block): v16 ASV `dd39` and `b329`, v16 ForHer
`ec5c` and `b329`; v17 ASV `dd39` and `692b`, v17 ForHer `ec5c` and `692b`. 454 bytes differ from
the v15 inputs and 453 from the relocated v16 inputs, 4 of them checksum bytes in each case.

## 12. The first build (`_previous_build_payload_in_airbreak_area/`)

The first build placed code and glyph together, 118 bytes at `0x080FDB80`, and had no label hooks.
That address is inside `0x080FCF98`–`0x080FFFFE`, the area airbreak-plus reserves for its own
payloads, so a later airbreak-plus build could place a payload of its own there. The folder keeps
that build complete, with its own `patch.json`, payload, source and README, and its v15 → v16
variant. Its outputs (`c8adb0d5…`, `fa57ae8b…`, `6cc9ecbd…`, `dd2e7055…`) were replaced in
`Fase1/Finais/Novos` by the outputs of this build under the same file names.
