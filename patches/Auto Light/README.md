# Auto Light (On / Off) for SX567-0401 ASV

This patch adds one setting, **Auto Light**, to the **My Options** list, below **Run Mask Fit**
(and below **Col. Palette** when that patch is present) and above **Airplane Mode**. It has two
options:

- **On** (default): the factory behaviour. Some time after the last key press the display and the
  key lights dim, and three seconds later they go off.
- **Off**: the display and the key lights stay lit. The automatic dimming and switching off is
  disabled.

The setting takes effect at once, without a restart, and is kept in the persistent settings. The
name is translated into the seven languages of the image; the two options use the factory words
for On and Off of each language.

The patch does not change the display light state machine. The factory firmware already has a
variable (ZBO) that stops the time-out when it is 1; the patch makes the time-out routine treat
"Auto Light = Off" the same way. ZBO keeps working as before.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are two variants of the same patch, for two input images (ASV line only):

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | base → base + Auto Light (`…-0401-AutoLight.bin`) | `60d7846b…` → `bb082c982889f313670a8d21fc32e6725654848d` |
| `from_v21/` | v21 → **v22** (`…_v22_…_PermodeLive_RampAuto_AutoLight.bin`) | `f5a8eb36…` → `015b8e5a80c3a0e7ad6dbeb5b661b22e91696df6` |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. The v21 image is the output
of the *Ramp Auto* package (`from_v20/`). This file describes the base variant; section 11 lists
what differs in the other.

## Input images and credit (added 2026-12-12)

The variant `.` of this patch starts from the base image of this collection, not from a factory image, and
`apply_patch.py` refuses any input whose SHA-1 is not the expected one. From a factory image the path is:

| Step | Model | SHA-1 |
|---|---|---|
| factory SX567-0401 image (not distributed here) | | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* | ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | ASV | `bb082c982889f313670a8d21fc32e6725654848d` |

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
| `patch.json` | The patch: 12 regions (306 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/autolight_code.bin` | 74 bytes of code injected at `0x0803FC00` |
| `payload/autolight.lst`, `payload/autolight.sym` | Disassembly and symbol map of the payload |
| `src/autolight.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_autolight.py` | Runs the time-out routine of an image in Unicorn (section 8.1) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8.2 |
| `from_v21/` | The other variant: `patch.json`, `apply_patch.py`, `payload/` (section 11) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1, checks that every patched site holds the expected
bytes, writes the new bytes, recomputes the block checksums and checks the SHA-1 of the result. If
anything does not match, nothing is written. For the v21 image use the `apply_patch.py` inside
`from_v21/`.

## 3. Background: how the factory firmware switches the display off

### 3.1 The display light object

The menu controller holds, at offset `0xB4`, the object that drives the five light outputs of the
front panel: the LCD backlight and the four key lights (output pointers at offsets `0x38` to
`0x48` of the object). The fields used here:

| Offset | Meaning |
|---|---|
| `0x00` | state: 0 = lit, 1 = dimmed, 2 = off |
| `0x01` | time-out policy chosen by the menu code ("phase"): 0 = no time-out, 1, 2, 3 = time-out |
| `0x04` | idle timer, restarted on every key press or dial turn |
| `0x10` | timer started when the outputs are dimmed |

The controller calls the object's periodic routine at `0x0806E036`:

```
0807A018  38 b5        push    {r3, r4, r5, lr}
0807A01A  04 46        mov     r4, r0
0807A01C  00 f0 79 f8  bl      #0x807a112          time-out
0807A020  20 46        mov     r0, r4
0807A022  00 f0 d5 f8  bl      #0x807a1d0          ambient light
0807A026  20 46        mov     r0, r4
0807A028  00 f0 3c f9  bl      #0x807a2a4          steady-state brightness
```

Names of these routines in airbreak-plus (`patches/s10_0401_stubs.S`): `0x0807A112`
`backlight_output_timeout_update`, `0x0807A2A4` `backlight_state_machine`, `0x0807A0A4`
`backlight_outputs_apply_state` (wake), `0x08066FC6` `variable_get_by_id`.

### 3.2 The time-out routine

`0x0807A112` is the only place that dims the outputs or switches them off because of inactivity.
Its beginning:

```
0807A112  38 b5        push    {r3, r4, r5, lr}
0807A114  04 46        mov     r4, r0
0807A116  20 78        ldrb    r0, [r4]
0807A118  02 28        cmp     r0, #2
0807A11A  30 d0        beq     #0x807a17e          already off: nothing to do
0807A11C  4f f4 17 70  mov.w   r0, #0x25c
0807A120  ec f7 51 ff  bl      #0x8066fc6          variable ZBO
0807A124  01 28        cmp     r0, #1
0807A126  2a d0        beq     #0x807a17e          ZBO = 1: no dimming, no switching off
0807A128  20 78        ldrb    r0, [r4]
0807A12A  01 28        cmp     r0, #1
0807A12C  0a d1        bne     #0x807a144
0807A12E  40 f6 b8 31  movw    r1, #0xbb8          dimmed: 3000 ms
0807A132  04 f1 10 00  add.w   r0, r4, #0x10
0807A136  f2 f7 64 ff  bl      #0x806d002          timer elapsed?
0807A13A  00 b3        cbz     r0, #0x807a17e
0807A13C  20 46        mov     r0, r4
0807A13E  bd e8 32 40  pop.w   {r1, r4, r5, lr}
0807A142  89 e7        b       #0x807a058          switch the outputs off (state 2)
```

The rest of the routine handles state 0 (lit): it picks the time-out from the policy byte (180000
ms for policy 1; for policies 2 and 3 a shorter one, 10000 ms and 25000 ms, when the routine
`0x08067466` answers 1, otherwise also 180000 ms; none for policy 0), asks whether the idle timer
at offset 4 has
run that long, and if so branches to `0x0807A080`, which dims the outputs and sets state 1.

`0x08067466` reads item `0x9E` of a settings table through the accessor `0x08066F76` and answers
1 when the value is 0; which setting that is was not decoded.

`0x0807A080` (dim) and `0x0807A058` (off) are reached from this routine only (the two branches at
`0x0807A17C` and `0x0807A142`). Waking on a key press goes through `0x0807A0A4`.

There is one more way the outputs go off, which is not a time-out. When the menu controller's
device state changes it calls `0x08079F8E` (from `0x0806DF5A`) with the new state. For states 3 to
7 that routine only selects the time-out policy; for any other state it switches the outputs off
at once (`0x0807A042`). Which device states those are was not decoded. This path is not changed
by the patch.

### 3.3 The factory variable ZBO

ZBO is option variable `0x025C` (two options, default 0, no name, no menu item, not a member of
any persistent group; its descriptor is at `0x08008BB0`). It is not stored, so it is 0 after
every start. Its only reader is the call above: with ZBO = 1 the time-out
routine returns before it looks at any timer, so a lit display stays lit.

### 3.4 The My Options lists and the option item

These are described in the README of the *Col. Palette* package (sections 3.4 and 3.5). In short:
the menu builder creates two My Options lists (A with 16 slots in the base image, B with 11); in
both, the last item is Airplane Mode, created by `0x08065D54` (an item bound to an option
variable) and appended by the call at `0x08061708` (list A) and `0x08061914` (list B). An option
item shows the name string of its variable and the string of the current option, and opens a page
with one line per option.

## 4. What the patched firmware does

- A new item is created for variable RXW (`0x023F`) in both My Options lists, just before
  Airplane Mode. With Col. Palette present the order is Run Mask Fit, Col. Palette, Auto Light,
  Airplane Mode; without it, Run Mask Fit, Auto Light, Airplane Mode.
- RXW is one of the reminder variables that the base image no longer uses (airbreak-plus removes
  the Reminders feature and keeps its variables for custom settings). It is a member of the
  persistent group of those variables (file `CSG.set`), so the choice is stored like the other
  settings. Value 0 is **On** and value 1 is **Off**; 0 is the default, and it is also the value
  that a device with settings already stored has for this unused variable.
- The time-out routine asks one question more. Where it read ZBO, it now calls `al_timeout_gate`,
  which returns 1 when ZBO is 1 or when RXW is 1. With Auto Light = Off the routine therefore
  returns before dimming, exactly as with ZBO = 1. With Auto Light = On it runs as in the factory
  firmware.
- The variable is read on every pass of the routine, so a change of the setting acts on the next
  pass. Changing from Off back to On does not switch anything off at once: the idle timer was
  restarted by the key presses that changed the setting, and the time-out counts from there.
- Nothing else of the display light is changed: wake on key press, brightness, ambient light
  handling and the explicit switch-off paths are the factory code.

## 5. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x08004560` | 1 | `string_96_max_len` | `0a` | `0d` |
| `0x08008972` | 1 | `var_name_string` | `de` | `60` |
| `0x0800897C` | 1 | `var_option_strings` | `de` | `ba` |
| `0x08020550` | 28 | `string_96_pointers` | `2c820108348201083c82010844820108408f01085882010864820108` | `75ff030867ff03085cff030852ff030849ff030840ff030835ff0308` |
| `0x08021B84` | 56 | `string_186_187_pointers` | `e4c001081cc1010860c1010884c10108c8c101080cc2010844c2010884c20108bcc20108f4c2010808c3010844c3010880c30108b8c30108` | `32ff03082fff03082bff030828ff030823ff03081fff03081bff030817ff030813ff03080fff03080bff030806ff030801ff0308fdfe0308` |
| `0x0803FC00` | 74 | `payload_code` | `ff` × 74 | `payload/autolight_code.bin` |
| `0x0803FEFD` | 131 | `texts` | `ff` × 131 | `UTF-8 text / section 5.2` |
| `0x0806153E` | 1 | `list_a_capacity` | `10` | `11` |
| `0x08061708` | 4 | `hook_airplane_a` | `03f0c0fb` | `def77afa` |
| `0x08061792` | 1 | `list_b_capacity` | `0b` | `0c` |
| `0x08061914` | 4 | `hook_airplane_b` | `03f0bafa` | `def774f9` |
| `0x0807A120` | 4 | `hook_timeout_gate` | `ecf751ff` | `c5f787fd` |

Plus the checksums of the two blocks that change (section 7). In total 288 bytes differ, 4 of them
checksum bytes.

### 5.1 `0x08008972`, `0x0800897C` — the variable

The descriptor of RXW is the 20-byte record at `0x0800896C`. Before:

```
0800896C  07 00 00 00 08 01 de 00 00 02 00 00 03 00 00 00 de 00 00 00
```

Offset 4 is the link to the persistent group, offset 6 the name string, offset 8 the default,
offset 9 the number of options, offset 0x0C the mask of allowed options, offset 0x10 the string of
the first option. String 222 (`de 00`) is an empty string. After:

```
08008972  60 00
0800897C  ba 00 00 00
```

Name string 96 (`0x60`), option strings from 186 (`0xBA`): 186 for value 0 (On), 187 for value 1
(Off). The default, the group link, the number of options and the mask are not changed.

### 5.2 `0x08004560`, `0x08020550`, `0x08021B84`, `0x0803FEFD` — the texts

Each string has an 8-byte record in the string directory (maximum length, then a pointer to its
per-language index array); the index array selects entries of the raw table of text pointers,
whose base is `0x0801FAD0`. String 96 uses the raw entries 672 to 678 (the 7 pointers at
`0x08020550`–`0x0802056B`), strings 186 and 187 the raw entries 2093 to 2106 (the 14 pointers at
`0x08021B84`–`0x08021BBB`), in the language order of the image (English, French, German, Italian,
Spanish, Portuguese, Dutch).

Strings 96, 186 and 187 belonged to the Reminders feature (a reminder name and two reminder
messages). The build checks that nothing refers to them in the input image, with the scan the
airbreak-plus patcher uses before it reuses a string: the name, units and option strings of every
variable descriptor, and configuration table 5.

The 21 pointers are redirected to new NUL-terminated UTF-8 texts written in erased flash at the
top of the configuration block (`0x0803FEFD`–`0x0803FF7F`). The old texts are left where they
were. The maximum length of string 96 goes from 10 to 13 (`0x08004560`); strings 186 and 187
already allow much more.

| String | Was | English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|---|---|
| 96 | Mask | Auto Light | Lumière auto | Auto-Licht | Luce auto | Luz auto | Luz auto | Auto licht |
| 186 | (filter reminder message) | On | On | Ein | On | Ence | Lig | Aan |
| 187 | (SD card reminder message) | Off | Off | Aus | Off | Apag | Desl | Uit |

The words of strings 186 and 187 are copies of the factory strings 319 (On) and 318 (Off) of each
language, the ones Airplane Mode shows. They had to be written again because an option variable
takes its option strings from consecutive string numbers, and the factory pair is in the order
Off, On, while this setting needs On for value 0. The build also checks that every character of
the seven names already occurs in factory texts of the same language.

Addresses of the new texts:

| String | English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|---|
| 96 | `0x0803FF75` | `0x0803FF67` | `0x0803FF5C` | `0x0803FF52` | `0x0803FF49` | `0x0803FF40` | `0x0803FF35` |
| 186 | `0x0803FF32` | `0x0803FF2F` | `0x0803FF2B` | `0x0803FF28` | `0x0803FF23` | `0x0803FF1F` | `0x0803FF1B` |
| 187 | `0x0803FF17` | `0x0803FF13` | `0x0803FF0F` | `0x0803FF0B` | `0x0803FF06` | `0x0803FF01` | `0x0803FEFD` |

```
0803FF75  41 75 74 6f 20 4c 69 67 68 74 00
0803FF40  4c 75 7a 20 61 75 74 6f 00
0803FF32  4f 6e 00
0803FF17  4f 66 66 00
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
08061708  03 f0 c0 fb  bl      #0x8064e8c       ->   08061708  de f7 7a fa  bl      #0x803fc00
08061914  03 f0 ba fa  bl      #0x8064e8c       ->   08061914  de f7 74 f9  bl      #0x803fc00
```

At both sites r0 is the list and r1 the Airplane Mode item just created. `al_menu_hook`
(`0x0803FC00`) appends the Auto Light item and then the Airplane Mode item. The calling code is
otherwise untouched; `scrollbar_add_item` (`0x08064E8C`) itself is not modified.

### 5.5 `0x0807A120` — the time-out routine

```
0807A11C  4f f4 17 70  mov.w   r0, #0x25c
0807A120  ec f7 51 ff  bl      #0x8066fc6       ->   0807A120  c5 f7 87 fd  bl      #0x803fc32
0807A124  01 28        cmp     r0, #1
0807A126  2a d0        beq     #0x807a17e
```

Only the target of the call changes. The instruction before it still loads the id of ZBO and the
two after it still compare the answer with 1. `variable_get_by_id` itself is not modified; every
other caller of it is unaffected.

## 6. The payload

`payload/autolight_code.bin` is 74 bytes at `0x0803FC00`–`0x0803FC49`.

### 6.1 Where it is

The flash below the airbreak-plus payload area that the earlier packages of this folder use for
code (`0x080FCD18`–`0x080FCF97`) is full: Col. Palette, Permode and Ramp Auto leave 4 bytes. The
other erased runs of the code block are either inside the airbreak-plus payload area or its code
caves, inside the ranges reserved for the other packages, or part of a region written by the base
package (its settings registry), so they are not used.

The code is therefore placed in the configuration block (`0x08004000`–`0x0803FFFF`), whose upper
part is erased in the factory image: `0x080222BC`–`0x0803FDFF` holds only `0xFF` in the factory
image, in the base image and in v21. The texts of this and of the earlier packages are already
written at the top of that run, growing downwards. The code is at a fixed address below them,
`0x0803FC00`, the same in both variants. It is ordinary flash: the processor executes from it as
from any other flash address, and the block has its own checksum, which the patch tool recomputes.
Two consequences are stated in section 9.

### 6.2 `al_menu_hook`

```
0803FC00  38 b5        push    {r3, r4, r5, lr}
0803FC02  04 46        mov     r4, r0              list
0803FC04  0d 46        mov     r5, r1              Airplane Mode item
0803FC06  40 f2 3f 20  movw    r0, #0x23f          RXW
0803FC0A  00 21        movs    r1, #0
0803FC0C  26 f0 a2 f8  bl      #0x8065d54          create the option item
0803FC10  01 46        mov     r1, r0
0803FC12  40 b1        cbz     r0, #0x803fc26
0803FC14  20 46        mov     r0, r4
0803FC16  25 f0 39 f9  bl      #0x8064e8c          previous target of the hooked call (list, new item)
0803FC1A  29 46        mov     r1, r5
0803FC1C  20 46        mov     r0, r4
0803FC1E  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803FC22  25 f0 33 b9  b.w     #0x8064e8c          scrollbar_add_item(list, Airplane Mode item)
0803FC26  29 46        mov     r1, r5              no item: do what the call did before
0803FC28  20 46        mov     r0, r4
0803FC2A  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803FC2E  25 f0 2d b9  b.w     #0x8064e8c
```

The new item is handed to the routine that the hooked call went to before, in place of the
Airplane Mode item. In the base image that routine is `scrollbar_add_item`, so the new item is
appended. In an image with Col. Palette it is that patch's hook, which appends its own item and
then the item it was given (section 11). Airplane Mode is appended after that. The Col. Palette
code is called, not modified.

### 6.3 `al_timeout_gate`

```
0803FC32  08 b5        push    {r3, lr}
0803FC34  27 f0 c7 f9  bl      #0x8066fc6          variable_get_by_id(ZBO); r0 was set by the caller
0803FC38  01 28        cmp     r0, #1
0803FC3A  05 d0        beq     #0x803fc48          ZBO = 1: answer 1, as before
0803FC3C  bd e8 08 40  pop.w   {r3, lr}
0803FC40  40 f2 3f 20  movw    r0, #0x23f          RXW
0803FC44  27 f0 bf b9  b.w     #0x8066fc6          answer = Auto Light setting (1 = Off)
0803FC48  08 bd        pop     {r3, pc}
```

### 6.4 Firmware functions called

| Address | Name | Use |
|---|---|---|
| `0x08065D54` | (item bound to an option variable) | creates the Auto Light item |
| `0x08064E8C` | `scrollbar_add_item` | appends an item to a list |
| `0x08066FC6` | `variable_get_by_id` | reads ZBO and RXW |

No RAM is used besides the stack, and no firmware data is written by the payload.

## 7. Checksums

Two of the three blocks of the image change: the configuration block (variable descriptor, string
records, texts, payload) and the code block (list capacities, three calls). Each block ends with
a CRC-16/CCITT over the block, stored so that the CRC of the whole block is zero.

| Block | Range | Checksum at | Before → after |
|---|---|---|---|
| Configuration | `0x08004000`–`0x0803FFFF` | `0x0803FFFE` | `dbb8` → `d606` |
| Code | `0x08040000`–`0x080FFFFF` | `0x080FFFFE` | `54fa` → `f0ef` |

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 The time-out routine with the patch, in Unicorn (`tools/unit_test_autolight.py`)

```
python tools/unit_test_autolight.py <image> [<image> ...]
```

The routine `0x0807A112` is executed from the image, including the injected `al_timeout_gate` when
the image has it. Three firmware routines that need the running system are replaced by stand-ins:
`variable_get_by_id` (answers from a table set by each test), the "timer elapsed?" question
(always yes, i.e. the time-out has run out) and `0x08067466`. The test records where the routine
goes: to `0x0807A080` (dim), to `0x0807A058` (off), or back to its caller (nothing happens).

| Situation | ZBO | Auto Light (RXW) | Base image, v21 (no patch) | Base + Auto Light, v22 |
|---|---|---|---|---|
| lit, time-out elapsed (policy 1) | 0 | On (0) | dim | dim |
| lit, time-out elapsed (policy 1) | 0 | Off (1) | dim | returns, stays lit |
| lit, time-out elapsed (policy 1) | 1 | On (0) | returns, stays lit | returns, stays lit |
| lit, time-out elapsed (policy 1) | 1 | Off (1) | returns, stays lit | returns, stays lit |
| lit, short time-out elapsed (policy 3) | 0 | On (0) | dim | dim |
| lit, short time-out elapsed (policy 3) | 0 | Off (1) | dim | returns, stays lit |
| lit, policy 0 (no time-out) | 0 | On (0) | returns | returns |
| dimmed, 3 s elapsed | 0 | On (0) | off | off |
| dimmed, 3 s elapsed | 0 | Off (1) | off | returns, stays dimmed |
| already off | 0 | On (0) | returns | returns |

Variables read in each run: `0x25C` only without the patch; `0x25C` and then `0x23F` with it,
except when ZBO is 1 (then `0x25C` only).

The two images without the patch are the control: there only ZBO stops the time-out, and the value
of RXW makes no difference (it is not even read). All 40 checks pass.

### 8.2 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses. The emulator shows what the firmware draws, not the light of the display, so the
time-out is observed where the firmware decides it: the emulator logs the instruction count at
which `0x0807A080` (dim) and `0x0807A058` (off) are executed, and counts the executions of the
time-out routine and of `al_timeout_gate`.

**Menu.** Home → My Options, dial down to the last items:

| Image | What the list shows | Screenshot |
|---|---|---|
| v21 (no patch) | Home, Ramp Time, Mask, Run Mask Fit, Col. Palette, Airplane Mode | `00` |
| v22 | the same, with Auto Light (On) between Col. Palette and Airplane Mode | `01` |
| v22, item opened | page "Auto Light" with Cancel, On (selected), Off | `02`, `03` |
| v22, Off chosen | the list shows Auto Light Off | `04` |
| base (no patch) | Home, Ramp Time, Mask, Run Mask Fit, Airplane Mode | `06` |
| base + Auto Light | Auto Light (On) between Run Mask Fit and Airplane Mode; Off after choosing it | `07`, `08` |

**Time-out.** Same script on three images: My Options, the dial moved to the last item, (v22 only)
the item opened and confirmed as On or changed to Off, Home at 1600 M instructions, therapy started
with the power key at 1900 M, then no key until 4700 M. With therapy running the factory firmware
uses its short time-out, 10 s, and one firmware second costs about 170 M instructions here.

| Run | Dim (`0x0807A080`) at | Off (`0x0807A058`) at | Time-out routine runs | `al_timeout_gate` runs |
|---|---|---|---|---|
| v21, no patch (control) | 3 609 355 756 | 4 113 355 597 | 1368 | 0 |
| v22, Auto Light On | 3 612 058 715 | 4 116 058 598 | 1367 | 1194 |
| v22, Auto Light Off | never | never | 1367 | 1367 |

- Without the patch, and with Auto Light = On, the outputs are dimmed 1.71 G instructions after the
  power key (10 s) and switched off 504 M instructions later (3 s). The two runs differ by one pass
  of the routine.
- With Auto Light = Off the routine runs just as often and neither `0x0807A080` nor `0x0807A058`
  is ever executed: the display and the key lights stay lit.
- In the On run the gate is executed 1194 times and not 1367 because the routine leaves before the
  call once the outputs are off (state 2), as in the factory code.
- The setting was changed from the menu in the same run that shows its effect: no restart.

The long time-out (180 s, the device idle on the Home screen) was not reached: it would take
about 31 G instructions. A run of 10 G instructions with Auto Light = On, idle on Home, executed
the routine 2945 times without dimming, as expected for that time-out. The change from Off back
to On within one run was not run in the emulator; the routine reads the variable on every pass
(the gate count equals the routine count), and section 8.1 covers both values.

| Screenshot | What it shows |
|---|---|
| `00_v21_My_Options_without_the_patch.png` | v21: the list ends with Col. Palette, Airplane Mode |
| `01_v22_My_Options_Auto_Light_On.png` | v22: Auto Light On between Col. Palette and Airplane Mode |
| `02_v22_Auto_Light_option_page.png` | v22: the option page, On selected |
| `03_v22_option_page_Off_highlighted.png` | v22: the dial moved to Off |
| `04_v22_My_Options_Auto_Light_Off.png` | v22: back in the list, Auto Light Off |
| `05_v22_Home_after_the_change.png` | v22: Home after the change |
| `06_base_My_Options_without_the_patch.png` | Base image: the list ends with Run Mask Fit, Airplane Mode |
| `07_base_patched_My_Options_Auto_Light_On.png` | Base + Auto Light: the new item, On |
| `08_base_patched_My_Options_Auto_Light_Off.png` | Base + Auto Light: after choosing Off |
| `09_v22_Auto_Light_Off_therapy_started.png` | v22: therapy started in the time-out run with Auto Light Off |

### 8.3 Package checks

- `apply_patch.py`: each variant applied to its input gives the output image byte for byte, and
  `--revert` gives the input back.
- `src/build_payload.py`: the payload rebuilt from `src/autolight.c` is identical to
  `payload/autolight_code.bin` in both variants, and the three hook instructions computed from the
  symbol addresses equal those in each `patch.json`.
- `tools/check_stack.py`: for each variant it finds the chain of packages behind the input image
  by SHA-1 (down to the stock image) and checks that no region of this patch touches an injected
  block of any of them, that nothing of this patch lies in the airbreak-plus payload area, in the
  other airbreak-plus code caves for 0401 or in the ranges reserved for the other packages, that
  the code and the texts replace erased flash only, and that the three hook instructions branch
  into the injected code. Result: OK for both variants. It lists the sites that an earlier package
  also wrote: one byte of the RXW descriptor (the base package cleared it when it took the
  variable from the Reminders feature) and, in the v21 variant, the two calls and the two list
  capacities that Col. Palette changed (section 11).
- `tools/check_readme.py`: the addresses and bytes quoted in this file match the images.

### 8.4 Not tested

- A real device. Nothing was flashed.
- The light itself. The emulator has no backlight; what was observed is the decision of the
  firmware (whether the routines that dim and switch off are executed).
- The 180-second time-out of the idle device in the emulator (section 8.2); it goes through the
  same call of the same routine as the 10-second one, and section 8.1 runs both.
- That the setting survives a power cycle. The emulator has no settings storage. The variable is a
  member of a persistent group, like the variable of Col. Palette.
- A device that already has stored settings. The stored value of the unused variable is expected
  to be 0, which is On.
- The translated names on screen. Only English was displayed; the build checks that every
  character of the other six names occurs in factory texts of the same language.

## 9. Notes

- The payload is in the configuration block, not in the code block (section 6.1). Anything that
  rewrote only the configuration block with factory content would remove the payload while the
  three calls in the code block still point at it. The same already holds for the texts and the
  variable descriptors of this and of the earlier packages; the images are always written whole.
- airbreak-plus takes RXW, with the other reminder variables, into its pool for custom settings.
  At the commit the base image was built from (`8bdccf4d`) no feature is assigned to RXW. A later
  airbreak-plus build that assigns RXW to a feature would conflict with this patch.
- Auto Light = Off stops every time-out of the routine, the short ones of policies 2 and 3
  included, so the display also stays lit in the situations where the factory firmware dims it
  sooner. The direct switch-off on a device state change (section 3.2) is not a time-out and still
  happens.
- If the display is already dimmed when the value becomes Off (not possible from the menu, since
  a key press wakes the display), it stays dimmed until the next key press.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (built with GCC 12.2, `-Os`). It compiles
`src/autolight.c` at `0x0803FC00` once per variant, with the firmware routines given as absolute
symbols, and compares the result with the stored payload and with the hook bytes of each
`patch.json`.

## 11. The v21 variant (`from_v21/`)

The v21 image already has Col. Palette, so three things differ from the base variant; everything
else (variable, strings, time-out hook, payload address) is the same.

| What | Base variant | v21 variant |
|---|---|---|
| Previous target of the two hooked calls | `0x08064E8C` (`scrollbar_add_item`) | `0x080FCD32` (`pal_menu_hook` of Col. Palette) |
| Hook bytes before, list A / list B | `03f0c0fb` / `03f0bafa` | `9bf013fb` / `9bf00dfa` |
| List capacities, A / B | 16 → 17 / 11 → 12 | 17 → 18 / 12 → 13 |
| Texts | `0x0803FEFD`–`0x0803FF7F` | `0x0803FD7D`–`0x0803FDFF` (below the texts of Roof 12cmH2O and Col. Palette) |
| Payload | calls `0x08064E8C` at `0x0803FC16` and `0x0803FC2E` | calls `0x080FCD32` there (SHA-1 `6332df15…` instead of `a0272d49…`) |
| Checksums, configuration / code | see section 7 | `0169` before, `06ec` after / `1cec` before, `613b` after |

In v21 the two calls already go to `pal_menu_hook`, which appends the Col. Palette item and then
the item it received. `al_menu_hook` gives it the Auto Light item, and appends Airplane Mode
itself afterwards, which gives the order Col. Palette, Auto Light, Airplane Mode. The two calls
and the two capacity bytes are therefore written by both packages, one after the other; the Col.
Palette payload is not changed.

## 12. Every address of the Auto Light feature

| Address | What |
|---|---|
| `0x08004560` | String 96 record: maximum length |
| `0x0800896C` | Descriptor of RXW (variable `0x023F`): name at `+0x06`, option strings at `+0x10` |
| `0x08008BB0` | Descriptor of ZBO (variable `0x025C`), not changed |
| `0x08020550` | Raw text pointers of string 96 (7) |
| `0x08021B84` | Raw text pointers of strings 186 and 187 (14) |
| `0x0803FC00` | `al_menu_hook` (payload) |
| `0x0803FC32` | `al_timeout_gate` (payload) |
| `0x0803FEFD` | New texts (base variant; `0x0803FD7D` in the v21 variant) |
| `0x0806153E`, `0x08061792` | Capacities of the two My Options lists |
| `0x08061708`, `0x08061914` | Calls that append Airplane Mode, now `bl al_menu_hook` |
| `0x08064E8C` | `scrollbar_add_item` |
| `0x08065D54` | Creates an item bound to an option variable |
| `0x08066FC6` | `variable_get_by_id` |
| `0x0806E036` | Menu controller: call of the display light periodic routine |
| `0x0807A018` | Display light periodic routine |
| `0x0807A058` | Switches the outputs off, all but output 3 (state 2) |
| `0x0807A080` | Dims the outputs (state 1) |
| `0x0807A0A4` | Wake: applies the lit state and restarts the idle timer |
| `0x0807A112` | Time-out routine |
| `0x0807A11C` | Loads the id of ZBO |
| `0x0807A120` | Call that read ZBO, now `bl al_timeout_gate` |
| `0x0807A2A4` | Steady-state brightness routine |
