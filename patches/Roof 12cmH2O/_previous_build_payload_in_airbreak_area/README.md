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

The patch applies to the two base images produced by the *Base iVAPS+AutoEPAP* package. The same
change on top of the v15 images (giving v16) is in `v15_to_v16/`.

Nothing here writes to a device. The tools only produce files.

| Model | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` | `c8adb0d58cae81717b0109663d518b1ca133f686` |
| ForHer | `9b102de94cf89526c13b378a76b1572d61f1d0f7` | `fa57ae8ba0731587bee0cdfcea00d46609d67069` |

Input names: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401.bin` and
`MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401.bin`. Output names: the same
with `-Roof12` before `.bin`.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 10 regions (277 bytes) with the bytes before and after, per model |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/roof.bin` | The 118 bytes injected at `0x080FDB80` |
| `payload/roof.lst`, `payload/roof.sym` | Disassembly and symbol map of the payload |
| `src/roof.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pairs |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_ceiling.py` | Runs the patched ceiling code of an image in Unicorn (section 8.2) |
| `screens/` | Emulator screenshots referred to in section 8 |
| `v15_to_v16/` | The same patch for the v15 images (section 11) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool refuses to write unless the input has a known SHA-1, every patched site holds exactly the
expected bytes and the result has the expected SHA-1. The three block checksums are recomputed.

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

## 4. What the patched firmware does

- **The item.** In AutoSet For Her the Settings list reads: Mode, Max Pressure, Min Pressure,
  **Roof 12cmH₂O**, Mask, … The item is an ordinary option item: press the dial, turn to choose
  On or Off, press to confirm.
- **Only in AutoSet For Her.** In every other mode the item is hidden and the list is the one the
  input image shows.
- **Languages.** The label exists in the seven languages of the image; On/Off are the factory
  strings.

  | Language | Label | Off / On |
  |---|---|---|
  | English | Roof 12cmH₂O | Off / On |
  | Français | Toit 12cmH₂O | Off / On |
  | Deutsch | Dach 12cmH₂O | Aus / Ein |
  | Italiano | Tetto 12cmH₂O | Off / On |
  | Español | Techo 12cmH₂O | Apag / Ence |
  | Português | Teto 12cmH₂O | Desl / Lig |
  | Nederlands | Dak 12cmH₂O | Uit / Aan |

  The Language list of these images offers English, Français, Español and Português: the
  enabled-language set (variable `LNC`) defaults to `0xA3`, while the image carries seven languages
  (allowed set `0x1AF`). The German, Italian and Dutch labels are stored and are used if those
  languages are enabled; the patch does not change which languages can be selected.

- **The subscript.** The factory font has no `₂` (the factory unit string is plain `cmH2O`). The
  patch adds that one glyph to the menu font.
- **Storage.** The setting is the reclaimed reminder variable `RPF` (variable id `0x0238`). It
  belongs to the custom-settings storage group of the base image (`CSG`), so it is saved like the
  other custom settings. Its default is On.
- **Effect.** With the setting On the code above behaves as before. With the setting Off the
  For Her flag is reported as 0 at that one place, so the ceiling is 20.0.

## 5. Changes to the image

Ten regions. `old` and `new` are the same in both models.

| Address | Bytes | Region | Before | After |
|---|---|---|---|---|
| `0x080088E6` | 2 | `var_name_string` | `de00` | `b800` |
| `0x080088F0` | 2 | `var_option_strings` | `de00` | `3e01` |
| `0x08021B4C` | 28 | `string_pointers` | `74bd0108acbd0108f0bd010818be010860be0108a0be0108d8be0108` | `71ff030862ff030853ff030843ff030833ff030824ff030816ff0308` |
| `0x0803FF16` | 106 | `string_text` | `ff` × 106 | `UTF-8 text / section 5.2` |
| `0x08060D2C` | 4 | `font_chain_link` | `00000000` | `ccdb0f08` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `50` |
| `0x08062414` | 4 | `hook_mask_item` | `9cf008ff` | `9bf0b4fb` |
| `0x080637C6` | 8 | `menu_registry_record` | `ffffffffffffffff` | `7f00380200080000` |
| `0x080B9A1A` | 4 | `hook_apnea_ceiling` | `03980068` | `44f0c4f8` |
| `0x080FDB80` | 118 | `payload` | `ff` × 118 | `payload/roof.bin` |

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

### 5.2 `0x08021B4C`, `0x0803FF16` — the label

String 184 was the reminder message "It's time to replace your tubing, contact care provider".
Reminders are disabled in the base image, and the base already reuses strings 72 and 183 of the
same family. The seven language pointers of string 184 (entries 2079 to 2085 of the raw string
table) now point to seven new NUL-terminated UTF-8 strings written into erased flash at the end
of the configuration block, from `0x0803FF16` to `0x0803FF7F`:

| Language | Pointer at | New text at |
|---|---|---|
| English | `0x08021B4C` | `0x0803FF71` |
| Français | `0x08021B50` | `0x0803FF62` |
| Deutsch | `0x08021B54` | `0x0803FF53` |
| Italiano | `0x08021B58` | `0x0803FF43` |
| Español | `0x08021B5C` | `0x0803FF33` |
| Português | `0x08021B60` | `0x0803FF24` |
| Nederlands | `0x08021B64` | `0x0803FF16` |

`₂` is U+2082, three bytes in UTF-8 (`e2 82 82`). The string record at `0x08004820` already
declares a maximum length of 67, so it is not changed. The old message text stays in flash,
unreferenced.

### 5.3 `0x08060D2C` — the glyph

The menu font (structure at `0x08060DB4`: 22 lines high, 1 bit per pixel) is a chain of character
ranges, each `{first, last, character table, next}`. The last range, at `0x08060D24`, is the single
character U+2116 and its `next` pointer is null:

```
before  16 21 16 21 1c 0d 06 08 00 00 00 00
after   16 21 16 21 1c 0d 06 08 cc db 0f 08
```

It now points to `roof_sub2_node` in the payload: a range holding U+2082 alone, with an
8-pixel-wide glyph drawn on lines 13 to 20 (capitals use lines 4 to 17).

### 5.4 `0x08061FBA` — list capacity

```
08061FBA  4f 22        movs      r2, #0x4f
08061FBA  50 22        movs      r2, #0x50
```

The Settings list is created with a fixed capacity; the append routine reports an error on a full
list. The base uses 79. On the base images 78 slots are in use, on the v15 images all 79, so the
capacity goes to 80.

### 5.5 `0x08062414` — the menu hook

```
08062410  01 00        movs      r1, r0               ; r1 = the Mask item
08062412  20 00        movs      r0, r4               ; r0 = the Settings list
08062414  9c f0 08 ff  bl        #0x80ff228           ; before: airbreak's therapy-section hook
08062414  9b f0 b4 fb  bl        #0x80fdb80           ; after:  roof_menu_hook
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
080B9A1A  44 f0 c4 f8  bl        #0x80fdba6           ; after: roof_ceiling_hook
```

The two instructions that load the For Her flag become one call. `roof_ceiling_hook` returns the
flag in `r0`, so the `cmp r0, #1` that follows is unchanged. Only the caller is changed; the
variable, its other nine readers and the shared variable functions are untouched.

## 6. The payload

118 bytes at `0x080FDB80`, in flash that is erased in the base images and in the v15 images.
Source: `src/roof.c`.

### 6.1 Layout

| Address | Size | Symbol | Content |
|---|---|---|---|
| `0x080FDB80` | 38 | `roof_menu_hook` | code |
| `0x080FDBA6` | 36 | `roof_ceiling_hook` | code |
| `0x080FDBCC` | 12 | `roof_sub2_node` | font range `{0x2082, 0x2082, roof_sub2_char, 0}` |
| `0x080FDBD8` | 8 | `roof_sub2_char` | character `{width 8, advance 8, 1 byte per line, bitmap}` |
| `0x080FDBE0` | 22 | `roof_sub2_bits` | bitmap, one byte per line |

### 6.2 `roof_menu_hook`

```
080FDB80  38 b5        push      {r3, r4, r5, lr}
080FDB82  04 46        mov       r4, r0               ; list
080FDB84  0d 46        mov       r5, r1               ; Mask item
080FDB86  4f f4 0e 70  mov.w     r0, #0x238
080FDB8A  00 21        movs      r1, #0
080FDB8C  68 f7 e2 f8  bl        #0x8065d54           ; create the option item of variable 0x238
080FDB90  01 46        mov       r1, r0
080FDB92  10 b1        cbz       r0, #0x80fdb9a
080FDB94  20 46        mov       r0, r4
080FDB96  67 f7 79 f9  bl        #0x8064e8c           ; append it to the list
080FDB9A  29 46        mov       r1, r5
080FDB9C  20 46        mov       r0, r4
080FDB9E  bd e8 38 40  pop.w     {r3, r4, r5, lr}
080FDBA2  01 f0 41 bb  b.w       #0x80ff228           ; previous target of the hooked call
```

### 6.3 `roof_ceiling_hook`

```
080FDBA6  03 98        ldr       r0, [sp, #0xc]       ; the caller's frame: sp is unchanged by bl
080FDBA8  00 68        ldr       r0, [r0]             ; the For Her flag
080FDBAA  01 28        cmp       r0, #1
080FDBAC  0c d1        bne       #0x80fdbc8           ; not For Her: return the flag as it is
080FDBAE  10 b5        push      {r4, lr}
080FDBB0  2d ed 02 0b  vpush     {d0}                 ; s0 is a live operand of the caller
080FDBB4  40 f2 38 20  movw      r0, #0x238
080FDBB8  69 f7 05 fa  bl        #0x8066fc6           ; read the setting
080FDBBC  bd ec 02 0b  vpop      {d0}
080FDBC0  00 28        cmp       r0, #0
080FDBC2  18 bf        it        ne
080FDBC4  01 20        movs      r0, #1               ; On: 1.  Off: 0
080FDBC6  10 bd        pop       {r4, pc}
080FDBC8  70 47        bx        lr
```

`lr` of the caller is free at this point: the function saved it on entry and makes calls before and
after. `r1`–`r3` and `r12` are not live across the replaced instructions. The stack stays 8-byte
aligned (16 bytes pushed).

### 6.4 Firmware functions called

| Address | Name | Use |
|---|---|---|
| `0x08065D54` | `menu_create_text_or_float` | creates the list item of an option variable |
| `0x08064E8C` | `scrollbar_add_item` | appends an item to a list |
| `0x08066FC6` | `variable_get_by_id` | reads a variable; airbreak's Auto EPAP payload calls it from therapy code too |
| `0x080FF228` | `custom_menu_hook_therapy` | previous target of the hooked call (base images) |

### 6.5 The glyph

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
| `0x08004000`–`0x0803FFFF` | `0x0803FFFE` | `dbb8` → `62f5` | `eadd` → `5390` |
| `0x08040000`–`0x080FFFFF` | `0x080FFFFE` | `54fa` → `e8a9` | `54fa` → `e8a9` |

272 bytes differ between input and output in each model, 4 of them checksum bytes.

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses. All runs ended without a fault.

| Image | Mode | Result |
|---|---|---|
| ForHer base + patch | AutoSet For Her | Mode, Max Pressure, Min Pressure, **Roof 12cmH₂O On**, Mask (`screens/01`) |
| v16 ForHer | AutoSet For Her | the same list, subscript drawn (`screens/02`) |
| v16 ForHer | APAP | Mode, Max Pressure, Min Pressure, Mask: no Roof item (`screens/03`) |
| ASV base + patch | ASV | Mode, EPAP, Min PS, Max PS, Mask: no Roof item (`screens/04`) |
| ForHer base, unpatched | AutoSet For Her | reference: Mode, Max Pressure, Min Pressure, Mask (`screens/00`) |
| v16 ForHer | AutoSet For Her | pressing the dial on the item opens the option page "Roof 12cmH₂O" with Off and On (`screens/05`); after choosing Off the list shows **Roof 12cmH₂O Off** (`screens/06`) |
| v16 ASV | iVAPS | …, Cycle, Mask, Learn Targets, Comfort: the v15 list, no Roof item (`screens/07`) |
| v16 ForHer | AutoSet For Her, language set to Português | Pressão Mín, **Teto 12cmH₂O Lig**, Máscara (`screens/08`) |
| v16 ForHer | AutoSet For Her, language set to Français | Pression min., **Toit 12cmH₂O On**, Masque (`screens/09`) |
| v16 ForHer | AutoSet For Her, language set to Español | Presión mín, **Techo 12cmH₂O Ence**, Masc (`screens/10`) |

The Language list shows four entries (`screens/11`), so the German, Italian and Dutch labels were
not seen on screen; exporting string 184 from the four output images with airbreak's
`as10_languages.py` returns all seven labels.

RAM `0x2000E780` (therapy integer variable `0x0C`), read at the end of a run:

| Image | State | Value |
|---|---|---|
| v16 ForHer | therapy running in AutoSet For Her | 1 |
| v16 ASV | therapy running in ASV | 0 |
| ForHer base | therapy not started (AutoSet For Her, APAP) | 0 |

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
| patched (both bases, both v16) | 1 | On | 12.0 |
| patched | 1 | Off | 20.0 |
| patched | 0 | On or Off | 20.0, setting not read |

With `s0` = 1.5 the For Her ceiling is 13.5 in every image where it is 12.0 above, which shows the
operand survives the call. The stack pointer is the same before and after. 42 cases, all pass.

### 8.3 Package checks

- `apply_patch.py` applied to both base images gives the recorded SHA-1; `--revert` gives the
  inputs back.
- `src/build_payload.py` rebuilds both payload variants byte for byte and recomputes the two hook
  instructions and the font pointer.
- The project's coexistence checker, run on the chain base → v14 → v15 → v16, passes: no injected
  block overlaps another and no hook leads into erased flash (`v15_to_v16/COEXISTENCE.md`).

### 8.4 Not tested

- A real obstructive apnoea, and therefore the pressure actually reached with the setting Off.
- Whether the setting survives a power cycle (it uses the same storage group as the other custom
  settings of the base image, which was not exercised here).
- The clinical effect of a 20 cmH₂O ceiling in this mode.

## 9. Notes

- With the setting Off only the ceiling changes. The slower response gains of AutoSet For Her
  (selected by the same flag at `0x080B993E`) stay as they are.
- The ceiling is also limited by therapy float variable 9 after the patched code, as in the
  factory firmware, so the response never passes that limit either.
- The glyph is added to the 22-line menu font only. The label is not used on any other screen.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (built and checked with GCC 12.2). It compiles
`src/roof.c` for `0x080FDB80` with the firmware functions as absolute symbols, compares the result
with `payload/roof.bin` and `v15_to_v16/payload/roof.bin`, and checks the hook bytes in both
`patch.json` files.

## 11. The v15 → v16 variant (`v15_to_v16/`)

The same ten regions applied to the v15 images of the *Learn Targets* package.

| Model | Input (SHA-1) | Output (SHA-1) |
|---|---|---|
| ASV | `b46cc8bf2a4248c0deda724f6b2a66b94587687e` | `6cc9ecbd5ccc2efbfb25390812fdf686da47654d` |
| ForHer | `593e1a141bd6a01eaf52887844a2a10e74a232a6` | `dd2e70555a2bb284421be192085be41dd703a94b` |

Two things differ from the base variant:

- At `0x08062414` the v15 images call `lt_hook_mask` (`0x080FD9B0`, bytes `9b f0 cc fa`), which
  appends Mask and then Learn Targets. The new bytes are the same (`9b f0 b4 fb`).
- The payload ends with `b.w 0x080FD9B0` instead of `b.w 0x080FF228`, so the Roof item is appended
  and then `lt_hook_mask` runs. `v15_to_v16/payload/roof.bin` differs from `payload/roof.bin` in
  those 4 bytes.

Checksums of the v16 images (configuration block, code block): ASV `2f7c` and `9aa2`, ForHer
`1e19` and `9aa2`; in the v15 inputs they are `9631` and `75cc`, and `a754` and `75cc`.
270 bytes differ in each model, 4 of them checksum bytes.
