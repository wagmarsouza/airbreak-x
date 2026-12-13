# Col. Palette (Blue / Pink) for SX567-0401

This patch adds one setting, **Col. Palette**, to the **My Options** list, between **Run Mask Fit**
and **Airplane Mode**. It has two options:

- **Blue**: the standard colour palette of the device (the one the ASV image uses).
- **Pink**: the *For Her* colour palette (the one the AutoSet For Her image uses).

The palette changes as soon as the option page closes: the list is redrawn with the new colours,
and so is every screen drawn after that (Home, the option pages, the clinical menu). The choice is
stored in a persistent setting, and the palette used at start-up is read from the same setting.

The default is the factory colour of each image: **Blue** on the ASV image, **Pink** on the
AutoSet For Her image.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are three variants of the same patch, for three input images:

| Folder | Input → output | ASV (SHA-1 in → out) | ForHer (SHA-1 in → out) |
|---|---|---|---|
| `.` | base → base + Col. Palette (`…-0401-ColPalette.bin`) | `60d7846b…` → `d3feafab758399760d506f62b2a0704ba407bb45` | `9b102de9…` → `dc07717f507b439f2fc1f593153a511f2d75ac01` |
| `from_v16_roof/` | v16 with Roof → **v18** (`…_v18_…_LearnTargets_Roof12_ColPalette.bin`) | `da38e7a0…` → `ab6bc65a40c2089c243edfaf22cf3ef5b4356050` | `2e76ea92…` → `0a27b59cfc2e239fb62c7e0f1b9adaaef091d88b` |
| `from_v17_roof/` | v17 with Roof → **v19** (`…_v19_…_LearnTargets_Roof12_ColPalette.bin`) | `6bb91646…` → `44e2e4e7392fcfb60bac800ca88d87516c5ea2ed` | `8b6149df…` → `a6a55d1639d692be48a6a18d7b22366f38a89dcc` |

The base images are the outputs of the *Base iVAPS+AutoEPAP* package. The v16 and v17 images are
the outputs of the *Roof 12cmH2O* package (`from_v15/` and `from_v16_relocated/`); with this patch
they are named **v18** (v16 + Roof + Col. Palette) and **v19** (v17 + Roof + Col. Palette). This file
describes the base variant; section 11 lists what differs in the other two.

## Input images and credit (added 2026-12-12)

The variant `.` of this patch starts from the base image of this collection, not from a factory image, and
`apply_patch.py` refuses any input whose SHA-1 is not the expected one. From a factory image the path is:

| Step | Model | SHA-1 |
|---|---|---|
| factory SX567-0401 image (not distributed here) | | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* | ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | ASV | `d3feafab758399760d506f62b2a0704ba407bb45` |
| + package *Base iVAPS+AutoEPAP* | ForHer | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| + this patch, variant `.` | ForHer | `dc07717f507b439f2fc1f593153a511f2d75ac01` |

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
| `patch.json` | The patch: 12 regions (369 bytes) with the bytes before and after, per model |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/palette_code.bin` | 112 bytes of code injected at `0x080FCD18` |
| `payload/palette.lst`, `payload/palette.sym` | Disassembly and symbol map of the payload |
| `src/palette.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pairs |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_palette.py` | Runs the patched code of an image in Unicorn (section 8.2) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8 |
| `from_v16_roof/`, `from_v17_roof/` | The other two variants: `patch.json`, `apply_patch.py`, `payload/` (section 11) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1 (ASV or ForHer), checks that every patched site holds
the expected bytes, writes the new bytes, recomputes the block checksums and checks the SHA-1 of
the result. If anything does not match, nothing is written. For the v16 and v17 images use the
`apply_patch.py` inside `from_v16_roof/` or `from_v17_roof/`.

## 3. Background: how the factory firmware chooses its colours

### 3.1 The palette table

The menu colours are not constants in the drawing code. They come from a table at `0x080F26F8`
that holds **two palettes** of 0x54 bytes each. A palette is 21 colours, 32 bits each
(`0x00BBGGRR`), in three blocks of seven:

```
palette 0 (standard)   FFFFFF 969696 646464 969696 404040 404040 000000
0x080F26F8             FFFFFF 969696 CC9900 FFFFFF 533900 404040 000000
                       533900 D0D0D0 FFFFFF FFFFFF FFFFFF 404040 000000

palette 1 (For Her)    FFFFFF 969696 646464 969696 404040 404040 000000
0x080F274C             FFFFFF 969696 B689BB FFFFFF 4E274C 404040 000000
                       4E274C D0D0D0 FFFFFF FFFFFF FFFFFF 404040 000000
```

The two palettes differ in three entries: the highlight colour (`CC9900`, blue, against `B689BB`,
pink) and its dark companion, which appears twice (`533900` against `4E274C`).

### 3.2 The palette index and the lookups

Which palette is used is one 32-bit index in RAM, at `0x6800BC14`. Four small routines return the
address of a block of the active palette, and each of them reads the index **every time it is
called**:

```
0806B258  12 48        ldr     r0, [pc, #0x48]   ; [0x0806B2A4] = 0x6800BC14
0806B25A  13 4a        ldr     r2, [pc, #0x4c]   ; [0x0806B2A8] = 0x080F26F8
0806B25C  00 68        ldr     r0, [r0]
0806B25E  54 21        movs    r1, #0x54
0806B260  01 fb 00 20  mla     r0, r1, r0, r2
0806B264  70 47        bx      lr
```

| Routine | Returns | Callers |
|---|---|---|
| `0x0806B258` | first block of the active palette | 12 |
| `0x0806B266` | second block (`+0x1C`) | 6 |
| `0x0806B276` | third block (`+0x38`) | 8 |
| `0x0806B286` | first block if the argument is 0, second block otherwise | 18 |

Right after them there is the only routine that writes the index:

```
0806B29E  01 49        ldr     r1, [pc, #4]   ; [0x0806B2A4] = 0x6800BC14
0806B2A0  08 60        str     r0, [r1]
0806B2A2  70 47        bx      lr
```

Because the drawing code asks for the colours on every draw, storing a new index is enough to
change the colours of everything that is drawn afterwards. No widget keeps a copy of the palette.

### 3.3 Where the index is set

The index is written once, at the end of the menu controller initialisation (`0x0806E278`), from
the variable **CTY** (id `0x025B`):

```
0806E2BA  40 f2 5b 20  movw    r0, #0x25b
0806E2BE  f8 f7 82 fe  bl      #0x8066fc6
0806E2C2  bd e8 32 40  pop.w   {r1, r4, r5, lr}
0806E2C6  fc f7 ea bf  b.w     #0x806b29e
```

`0x08066FC6` is `variable_get_by_id`. The branch at `0x0806E2C6` is the only caller of the index
setter, and `0x0806E2BA` is the only instruction in the code that loads the id `0x025B`. CTY is an option variable
whose descriptor is at `0x08008B9C`; it differs between the two images (default 0 and only option
0 allowed on ASV, default 1 on For Her) and it does not belong to any persistent group, so its
value is the image's default at every start-up. That is the whole difference in colour between the
two images.

### 3.4 The My Options lists

`gui_create_menus` (`0x08061434`) builds two My Options lists (both titled with string 2). The
emulator shows that both are built at start-up.

| List | Created at | Capacity | Capacity immediate | Airplane Mode appended at |
|---|---|---|---|---|
| A | `0x08061542` | 16 | `0x0806153E` | `0x08061708` |
| B | `0x08061796` | 11 | `0x08061792` | `0x08061914` |

Both lists are full in the factory code (16 and 11 appends). In both, the last three appends are
the Run Mask Fit button (string 54), an item created by `0x0806573A` that did not show on screen in
the emulator runs, and the Airplane Mode item (variable `0x022F`):

```
080616FA  00 21        movs    r1, #0
080616FC  40 f2 2f 20  movw    r0, #0x22f
08061700  04 f0 28 fb  bl      #0x8065d54
08061704  01 00        movs    r1, r0
08061706  20 00        movs    r0, r4
08061708  03 f0 c0 fb  bl      #0x8064e8c
```

`0x08065D54` is `menu_create_text_or_float` (it creates the list item of a variable) and
`0x08064E8C` is `scrollbar_add_item` (r0 = list, r1 = item). The same six instructions are at
`0x08061906` for list B.

### 3.5 The option item and its methods

For an option variable, `menu_create_text_or_float` creates an item of 0x18 bytes (constructor
`0x08065C0E`) with the method table at `0x080F3714` (31 entries), and an option page that the item
keeps at offset `0x14`. Three entries of that table handle the editing:

| Entry | Offset | Routine | Role |
|---|---|---|---|
| 16 | `0x40` | `0x08065BC6` | update |
| 18 | `0x48` | `0x08065BD8` | enter editing: the screen goes to the option page |
| 19 | `0x4C` | `0x08065BF0` | leave editing: called when the option page closes |

```
08065BF0  10 b5        push    {r4, lr}
08065BF2  04 46        mov     r4, r0
08065BF4  60 69        ldr     r0, [r4, #0x14]
08065BF6  07 f0 2a fc  bl      #0x806d44e
08065BFA  38 b1        cbz     r0, #0x8065c0c
08065BFC  20 46        mov     r0, r4
08065BFE  07 f0 b7 fb  bl      #0x806d370
08065C02  01 68        ldr     r1, [r0]
08065C04  bd e8 10 40  pop.w   {r4, lr}
08065C08  89 68        ldr     r1, [r1, #8]
08065C0A  08 47        bx      r1
08065C0C  10 bd        pop     {r4, pc}
```

Entry 19 gets the parent of the item (the list) and calls its method at offset 8, which gives the
screen back to the list; the list is then redrawn. In the emulator it runs once each time the
option page closes, and at that moment the variable already holds the confirmed choice.

## 4. What the patched firmware does

- **The setting.** The base images (airbreak-plus) release the reminder variables of the factory
  firmware and keep them in a persistent group (CSG). This patch uses one of them, **RXF** (id
  `0x023C`, default 0, two options): its name becomes string 97 and its two options strings 98
  and 99. Value 0 is Blue, value 1 is Pink. On the For Her image the default becomes 1.
- **The texts.** Strings 97, 98 and 99 were the names of three reminders (Water Tub, Tube,
  Filter), which no variable descriptor or message table refers to in the base images. They are redefined in the
  seven languages of the image (section 5.2).
- **The item.** The two calls that append Airplane Mode go to `pal_menu_hook`. It creates the item
  of variable `0x023C`, appends it, and then appends Airplane Mode. The capacity of each list
  grows by one.
- **On the fly.** The Col. Palette item gets its own copy of the method table, in RAM, in which
  entry 19 (leave editing) is `pal_leave_edit`: it stores the value of the setting as the palette
  index and then runs the factory method. So the palette changes exactly when the option page
  closes, and the redraw that follows already uses it. Cancelling the page leaves the setting, and
  therefore the palette, as it was. No other item is affected: the factory table and the factory
  method are not modified.
- **At start-up.** The menu controller initialisation reads variable `0x023C` instead of `0x025B`,
  so the device starts with the stored choice.

Nothing else changes: the lookups, the palette table, the other items of My Options and the
clinical menu are the factory ones.

## 5. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x08004568` | 1 | `string_97_max_len` | `0a` | `0d` |
| `0x08008936` | 1 | `var_name_string` | `de` | `61` |
| `0x08008938` | 1 | `var_default` | `00` | `00 (ASV) / 01 (ForHer)` |
| `0x08008940` | 1 | `var_option_strings` | `de` | `62` |
| `0x0802056C` | 84 | `string_pointers` | `4c8f0108588f010850760108648f01086c8f0108788f0108848f01086c820108748201087c8201088882010894820108948201089c820108908f0108988f0108908f0108a08f0108a08f0108a08f0108908f0108` | `73ff030865ff030859ff03084cff030840ff030833ff030828ff030823ff03081eff030819ff030815ff030810ff03080bff030805ff030800ff0308fbfe0308f6fe0308f1fe0308ecfe0308e7fe0308e2fe0308` |
| `0x0803FEE2` | 158 | `texts` | `ff` × 158 | `UTF-8 text / section 5.2` |
| `0x0806153E` | 1 | `list_a_capacity` | `10` | `11` |
| `0x08061708` | 4 | `hook_airplane_a` | `03f0c0fb` | `9bf013fb` |
| `0x08061792` | 1 | `list_b_capacity` | `0b` | `0c` |
| `0x08061914` | 4 | `hook_airplane_b` | `03f0bafa` | `9bf00dfa` |
| `0x0806E2BC` | 1 | `boot_palette_variable` | `5b` | `3c` |
| `0x080FCD18` | 112 | `payload_code` | `ff` × 112 | `payload/palette_code.bin` |

Plus the checksums of the two blocks that change (section 7). In total 347 bytes differ on the ASV
image and 348 on the For Her image (the default), 4 of them checksum bytes.

### 5.1 `0x08008936`, `0x08008938`, `0x08008940` — the variable

The descriptor of RXF is the 20-byte record at `0x08008930`. Before:

```
08008930  07 00 00 00 08 01 de 00 00 02 00 00 03 00 00 00 de 00 00 00
```

Offset 4 is the link to the persistent group, offset 6 the name string, offset 8 the default,
offset 9 the number of options, offset 0x0C the mask of allowed options, offset 0x10 the string of
the first option. String 222 (`de 00`) is an empty string. After:

```
08008936  61 00
08008940  62 00 00 00
```

Name string 97 (`0x61`), option strings from 98 (`0x62`): 98 for value 0, 99 for value 1. The
default at `0x08008938` stays `00` on the ASV image and becomes `01` on the For Her image. The
group link, the number of options and the mask are not changed.

### 5.2 `0x08004568`, `0x0802056C`, `0x0803FEE2` — the texts

Each string has an 8-byte record in the string directory (maximum length, then a pointer to its
per-language index array); the index array selects entries of the raw table of text pointers,
whose base is `0x0801FAD0`. Strings 97, 98 and 99 use the raw entries 679 to 699, i.e. the 21
pointers at `0x0802056C`–`0x080205BF`, in the language order of the image (English, French,
German, Italian, Spanish, Portuguese, Dutch).

The 21 pointers are redirected to new NUL-terminated UTF-8 texts written in erased flash at the
end of the configuration block (`0x0803FEE2`–`0x0803FF7F`). The old texts are left where they
were. The maximum length of string 97 goes from 10 to 13 (`0x08004568`); the other two already
allow enough (8 and 6).

| String | Was | English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|---|---|
| 97 | Water Tub | Col. Palette | Palette coul. | Farbpalette | Palette col. | Paleta col. | Paleta cores | Kleurpalet |
| 98 | Tube | Blue | Bleu | Blau | Blu | Azul | Azul | Blauw |
| 99 | Filter | Pink | Rose | Rosa | Rosa | Rosa | Rosa | Roze |

Addresses of the new texts:

| String | English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|---|
| 97 | `0x0803FF73` | `0x0803FF65` | `0x0803FF59` | `0x0803FF4C` | `0x0803FF40` | `0x0803FF33` | `0x0803FF28` |
| 98 | `0x0803FF23` | `0x0803FF1E` | `0x0803FF19` | `0x0803FF15` | `0x0803FF10` | `0x0803FF0B` | `0x0803FF05` |
| 99 | `0x0803FF00` | `0x0803FEFB` | `0x0803FEF6` | `0x0803FEF1` | `0x0803FEEC` | `0x0803FEE7` | `0x0803FEE2` |

```
0803FF73  43 6f 6c 2e 20 50 61 6c 65 74 74 65 00
0803FF23  42 6c 75 65 00
0803FF00  50 69 6e 6b 00
0803FF33  50 61 6c 65 74 61 20 63 6f 72 65 73 00
```

### 5.3 `0x0806153E`, `0x08061792` — list capacities

```
0806153E  10 22        movs    r2, #0x10        ->   0806153E  11 22        movs    r2, #0x11
08061792  0b 22        movs    r2, #0xb         ->   08061792  0c 22        movs    r2, #0xc
```

r2 is the capacity passed to the list constructor (`bl 0x08065358` at `0x08061542` and
`0x08061796`). Both lists were full, so each gets one more slot for the new item.

### 5.4 `0x08061708`, `0x08061914` — the menu hooks

```
08061708  03 f0 c0 fb  bl      #0x8064e8c       ->   08061708  9b f0 13 fb  bl      #0x80fcd32
08061914  03 f0 ba fa  bl      #0x8064e8c       ->   08061914  9b f0 0d fa  bl      #0x80fcd32
```

At both sites r0 is the list and r1 the Airplane Mode item just created. `pal_menu_hook`
(`0x080FCD32`) appends the Col. Palette item and then the Airplane Mode item with the same
`scrollbar_add_item`. The calling code is otherwise untouched; `scrollbar_add_item` itself is not
modified.

### 5.5 `0x0806E2BC` — the palette at start-up

```
0806E2BA  40 f2 5b 20  movw    r0, #0x25b       ->   0806E2BA  40 f2 3c 20  movw    r0, #0x23c
```

One byte of the immediate. The value read is passed to the index setter exactly as before.
Variable CTY is no longer read by anything; its descriptor is not changed.

## 6. The payload

`payload/palette_code.bin` is 112 bytes at `0x080FCD18`–`0x080FCD87`.

### 6.1 Where it is

The factory image ends at `0x080FCD17`; `0x080FCD18`–`0x080FCF97` (640 bytes) is erased in the
factory image, in the base images and in the v16 and v17 images. The airbreak-plus payload area
starts right after it, at `0x080FCF98`. This range is not in the list of code caves that
airbreak-plus uses for firmware 0401, and it is not one of the ranges that
`airbreak-plus_code_caves_0401.diff` (parent folder) reserves for the other packages. After this
patch `0x080FCD88`–`0x080FCF97` (528 bytes) is still erased.

| Symbol | Address | Size |
|---|---|---|
| `pal_leave_edit` | `0x080FCD18` | 26 |
| `pal_menu_hook` | `0x080FCD32` | 78 of code, then its two literals (8 bytes, to `0x080FCD87`) |

### 6.2 `pal_leave_edit`

```
080FCD18  10 b5        push    {r4, lr}
080FCD1A  04 46        mov     r4, r0
080FCD1C  4f f4 0f 70  mov.w   r0, #0x23c
080FCD20  6a f7 51 f9  bl      #0x8066fc6
080FCD24  6e f7 bb fa  bl      #0x806b29e
080FCD28  20 46        mov     r0, r4
080FCD2A  bd e8 10 40  pop.w   {r4, lr}
080FCD2E  68 f7 5f bf  b.w     #0x8065bf0
```

Reads the setting (`variable_get_by_id(0x23C)`), stores the value as the palette index (the
factory setter at `0x0806B29E`) and continues in the factory method `0x08065BF0` with the item in
r0.

### 6.3 `pal_menu_hook`

```
080FCD32  2d e9 f0 41  push.w  {r4, r5, r6, r7, r8, lr}
080FCD36  06 46        mov     r6, r0
080FCD38  0f 46        mov     r7, r1
080FCD3A  4f f4 0f 70  mov.w   r0, #0x23c
080FCD3E  00 21        movs    r1, #0
080FCD40  69 f7 08 f8  bl      #0x8065d54
080FCD44  04 46        mov     r4, r0
080FCD46  a0 b1        cbz     r0, #0x80fcd72
080FCD48  d0 f8 00 80  ldr.w   r8, [r0]
080FCD4C  0c 4b        ldr     r3, [pc, #0x30]   ; [0x080FCD80] = 0x080F3714
080FCD4E  98 45        cmp     r8, r3
080FCD50  0b d1        bne     #0x80fcd6a
080FCD52  7c 20        movs    r0, #0x7c
080FCD54  67 f7 02 f8  bl      #0x8063d5c
080FCD58  05 46        mov     r5, r0
080FCD5A  30 b1        cbz     r0, #0x80fcd6a
080FCD5C  7c 22        movs    r2, #0x7c
080FCD5E  41 46        mov     r1, r8
080FCD60  6b f7 e4 fb  bl      #0x806852c
080FCD64  07 4b        ldr     r3, [pc, #0x1c]   ; [0x080FCD84] = 0x080FCD19
080FCD66  eb 64        str     r3, [r5, #0x4c]
080FCD68  25 60        str     r5, [r4]
080FCD6A  21 46        mov     r1, r4
080FCD6C  30 46        mov     r0, r6
080FCD6E  68 f7 8d f8  bl      #0x8064e8c
080FCD72  39 46        mov     r1, r7
080FCD74  30 46        mov     r0, r6
080FCD76  bd e8 f0 41  pop.w   {r4, r5, r6, r7, r8, lr}
080FCD7A  68 f7 87 b8  b.w     #0x8064e8c
080FCD7E  00 bf        nop
080FCD80  14 37 0f 08 19 cd 0f 08
```

1. Creates the item of variable `0x023C` (`menu_create_text_or_float(0x23C, 0)`).
2. If the item was created and its method table is the factory one (`0x080F3714`), allocates
   0x7C bytes (31 entries), copies the factory table into them, replaces entry 19 (offset `0x4C`)
   by `pal_leave_edit` and makes the item use the copy. The copy lives as long as the item, which
   is never destroyed (the lists are built once, at start-up).
3. Appends the item to the list.
4. Appends the Airplane Mode item (tail call to `scrollbar_add_item`).

If the item cannot be created, only Airplane Mode is appended, as in the factory code. If there is
no memory for the table copy, the item is appended with the factory table: it still stores the
choice, which then takes effect at the next start-up.

### 6.4 Firmware functions called

| Address | Name | Use |
|---|---|---|
| `0x08063D5C` | `malloc` | the table copy |
| `0x0806852C` | block copy (`memcpy` argument order) | the table copy |
| `0x08064E8C` | `scrollbar_add_item` | append to the list |
| `0x08065D54` | `menu_create_text_or_float` | create the item |
| `0x08066FC6` | `variable_get_by_id` | read the setting |
| `0x0806B29E` | palette index setter | make the choice the active palette |
| `0x08065BF0` | option item, leave editing | the factory method that `pal_leave_edit` continues in |

The names are those of airbreak's `patches/s10_0401_stubs.S` where it has one.

## 7. Checksums

The image has three blocks, each ending with a big-endian CRC-16/CCITT-FALSE of the rest of the
block. `apply_patch.py` recomputes them.

| Block | Range | ASV | ForHer |
|---|---|---|---|
| boot | `0x08000000`–`0x08003FFF` | unchanged | unchanged |
| configuration | `0x08004000`–`0x0803FFFF` | `dbb8` → `b7fc` | `eadd` → `20df` |
| code | `0x08040000`–`0x080FFFFF` | `54fa` → `953c` | `54fa` → `953c` |

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses. All runs listed ended without a fault.

| Image | Steps | Result |
|---|---|---|
| ASV base, unpatched | Home → My Options | reference: Home, Ramp Time, Mask, Run Mask Fit, Airplane Mode (`screens/00`) |
| ForHer base, unpatched | Home → My Options | reference: the same five rows, pink highlight (`screens/01`) |
| ASV base + patch | Home → My Options | Home, Ramp Time, Mask, Run Mask Fit, **Col. Palette Blue**, Airplane Mode (`screens/02`) |
| ASV base + patch | dial down the list | the item takes the highlight like the others (`screens/03`); the list ends at Airplane Mode (`screens/04`) |
| ASV base + patch | press the dial on the item | option page "Col. Palette" with Blue (current) and Pink (`screens/05`); dial to Pink (`screens/06`) |
| ASV base + patch | confirm Pink | the list is redrawn at once with the pink highlight and shows **Col. Palette Pink** (`screens/07`) |
| ASV base + patch | Home key, then My Options again | Home screen in pink (`screens/08`); My Options in pink (`screens/09`) |
| ASV base + patch | open the page again, dial to Blue | the option page is drawn in pink, Pink marked as current (`screens/10`, `screens/11`) |
| ASV base + patch | confirm Blue, Home key | the list is redrawn in blue and shows **Col. Palette Blue** (`screens/12`); Home screen in blue (`screens/13`) |
| ASV base + patch | open the page, dial to Pink, back to Cancel, press | Cancel highlighted (`screens/23`); the list stays blue with **Col. Palette Blue** (`screens/24`) |
| ASV v19 (v17 + patch) | Blue → Pink, Home key | list in pink with **Col. Palette Pink** (`screens/14`); Home screen in pink (`screens/15`) |
| ForHer base + patch | start-up, Home → My Options | Home screen in pink (`screens/16`); the list shows **Col. Palette Pink** (`screens/17`) |
| ForHer base + patch | open the page, choose Blue | option page with Pink as current (`screens/18`); after confirming, the list is blue with **Col. Palette Blue** (`screens/19`); Home screen in blue (`screens/20`) |
| ForHer base + patch | Language set to Português in the clinical menu, clinical menu left, My Options | Início, T. rampa, Máscara, Ajustar máscara, **Paleta cores Rosa**, Modo avião (`screens/25`); option page "Paleta cores" with Cancelar, Azul, Rosa (`screens/26`) |
| ForHer v18 (v16 + patch) | Pink → Blue | list in blue with **Col. Palette Blue** (`screens/21`) |
| ForHer v19 (v17 + patch) | Pink → Blue | list in blue with **Col. Palette Blue** (`screens/22`) |

Values read at the end of the runs (palette index = RAM `0x6800BC14`; the two counters are the
number of times the first instruction of each routine was executed):

| Image | Run | Palette index | `pal_menu_hook` | `pal_leave_edit` |
|---|---|---|---|---|
| ASV base, unpatched | My Options opened | 0 | — | — |
| ForHer base, unpatched | My Options opened | 1 | — | — |
| ASV base + patch | list walked, item not opened | 0 | 2 | 0 |
| ASV base + patch | Blue → Pink | 1 | 2 | 1 |
| ASV base + patch | Blue → Pink → Blue | 0 | 2 | 2 |
| ASV base + patch | page opened and cancelled | 0 | 2 | 1 |
| ASV v19 (v17 + patch) | Blue → Pink | 1 | 2 | 1 |
| ForHer base + patch | list walked, item not opened | 1 | 2 | 0 |
| ForHer base + patch | Pink → Blue | 0 | 2 | 1 |
| ForHer v18 (v16 + patch) | Pink → Blue | 0 | 2 | 1 |
| ForHer v19 (v17 + patch) | Pink → Blue | 0 | 2 | 1 |

`pal_menu_hook` runs twice at start-up (once per My Options list) and `pal_leave_edit` once each
time the option page closes. The seven screens captured on the ASV base and on the ASV v19 image
along the same steps are identical pixel for pixel, and so are the five screens captured on the
For Her base, v18 and v19 images.

### 8.2 Unit test (`tools/unit_test_palette.py`)

```
python tools/unit_test_palette.py <image> [<image> ...]
```

Runs code of the image itself in Unicorn, with stubs only for the firmware functions named below:

1. **Start-up palette**: the real tail of the menu controller initialisation
   (`0x0806E2BA`–`0x0806B2A2`) with a stub for `variable_get_by_id`. A patched image reads
   variable `0x023C`, an unpatched one `0x025B`; the value read becomes the palette index.
2. **Lookups**: the four real lookups with the index 0 and 1 return addresses one palette apart,
   and the highlight colours read through them are `CC9900`/`533900` for 0 and `B689BB`/`4E274C`
   for 1.
3. **Menu hook** (the real `pal_menu_hook`, the real block copy; stubs for the item constructor,
   the allocator and the list append): the constructor is called with `(0x23C, 0)`; the item gets
   a 124-byte copy of the method table in which only entry 19 differs; the list receives the new
   item first and Airplane Mode second; r4–r11 and sp are preserved. Degraded cases: no item →
   only Airplane Mode appended; no memory → item appended with the factory table; an item with
   another method table → appended untouched.
4. **Leave-edit method** (the real `pal_leave_edit` and the real index setter; stubs for
   `variable_get_by_id` and the factory method): it reads variable `0x023C`, the palette index
   holds the value before the factory method runs, and the factory method receives the item.

Result on the unpatched ASV base (4 cases) and on the six patched images (12 cases each): all
passed.

### 8.3 Package checks

- `apply_patch.py`: each variant applied to its two inputs gives the output images byte for byte,
  and `--revert` gives the inputs back.
- `src/build_payload.py`: the payload rebuilt from `src/palette.c` is identical to
  `payload/palette_code.bin` in the three variants, and the two hook instructions computed from the
  symbol address equal those in each `patch.json`.
- `tools/check_stack.py`: for each variant and model it finds the chain of packages behind the
  input image by SHA-1 (down to the stock image) and checks that no region of this patch touches
  an injected block of any of them, that nothing of this patch lies in the airbreak-plus payload
  area, in the other airbreak-plus code caves for 0401 or in the ranges reserved for the other
  packages, that the injected code and the new text replace erased flash only, and that both hooks
  branch into the injected code. All passed. The only site that another package also wrote is the
  option-strings field of the RXF descriptor (`0x08008940`), which the base package set to the
  empty string when it released the variable.
- The three strings read back from the six output images in the seven languages are the ones of
  section 5.2.
- `tools/check_readme.py`: the addresses and bytes quoted in this file match the images.

### 8.4 Not tested

- A real device. No image was written to hardware.
- Persistence across a power cycle: the emulator runs do not keep the settings memory between
  runs. The start-up path was tested as a unit (section 8.2) and with the default value (the For
  Her image starts in pink, the ASV image in blue).
- A device that already has stored settings: RXF is an existing persistent variable, so such a
  device may keep its stored value (0 unless something changed it) instead of taking the new
  default. On the For Her image that would mean a first start in blue until Pink is chosen.
- Languages on screen other than English and Portuguese. French and Spanish can be selected but
  were not run; German, Italian and Dutch cannot (the Language list of these images offers four
  languages). The texts of all seven were read back from the images (section 8.3).
- Screens that the emulator does not reach (therapy screens with a mask on, the sleep report with
  data, alarms). They take their colours from the same four lookups.

## 9. Notes

- The item between Run Mask Fit and Airplane Mode in the factory code (`0x0806573A`) is appended
  before the new one. If a configuration shows it, the order is Run Mask Fit, that item,
  Col. Palette, Airplane Mode.
- My Options list B was not seen on screen in the emulator (the runs show list A or B without
  telling which); both lists get the item, by the same hook.
- Cancelling the option page runs `pal_leave_edit` too (measured: once). It re-applies the stored
  value, so nothing changes.
- The patch re-uses variable RXF and strings 97–99. A later package that wants one of the released
  reminder variables or strings must take another one.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (GCC 12.2 was used). It compiles `src/palette.c`
with `-mcpu=cortex-m4 -mthumb -Os -ffreestanding -nostdlib`, `.text` at `0x080FCD18` and the
firmware functions as absolute symbols, and compares the result with the stored payload and with
the hook bytes of each `patch.json`.

## 11. The other two variants

The code, the hooks, the variable and the capacities are the same in the three variants, and so is
`payload/palette_code.bin`: in all six input images the two hooked calls still go to
`scrollbar_add_item`. What differs:

| | `.` | `from_v16_roof/` and `from_v17_roof/` |
|---|---|---|
| New texts | `0x0803FEE2`–`0x0803FF7F` | `0x0803FE00`–`0x0803FE9D` (below the texts of Roof 12cmH2O) |
| The 21 pointers at `0x0802056C` | point into the range above | point into the range above |
| Checksums | section 7 | those of each image |

`from_v16_roof/` and `from_v17_roof/` have the same regions; they differ in the input images (and
therefore in the SHA-1s and checksums). In the v18 and v19 images the item is the same on screen
(`screens/14`, `screens/21`, `screens/22`), and the clinical menu of those images is not touched
by this patch.
