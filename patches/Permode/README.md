# Permode on the fly (SX567-0401)

*Permode* makes the therapy screen follow the therapy mode:

- **round dial** in the single-pressure modes (CPAP, AutoSet, APAP, AutoSet For Her);
- **bar**, plus a second page with **data rows** (Leak, RR, MV, Vt), in the bilevel and ventilation
  modes (S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC).

The input images already contain the first version of Permode. It chooses the layout from the mode,
but only once, when the device starts: after a mode change the old layout stays until the device is
restarted. **This patch completes it: the layout follows the mode at once, without a restart.**
The mode-to-layout rule is the same as before.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are two variants of the same patch, for two input images:

| Folder | Input → output | ASV (SHA-1 in → out) | ForHer (SHA-1 in → out) |
|---|---|---|---|
| `.` | base → base + Permode on the fly (`…-0401-PermodeLive.bin`) | `60d7846b…` → `63991dced649e5eee402c4c9e152b6768c502b27` | `9b102de9…` → `dbd5df4f7fdf57636968dd774000fe0f027f6690` |
| `from_v19/` | v19 → **v20** (`…_v20_…_LearnTargets_Roof12_ColPalette_PermodeLive.bin`) | `44e2e4e7…` → `1cdcb7c3753609e55917ceb52e63b579bcc685b7` | `a6a55d16…` → `900b9febff62cd45739c293c20443e10c8e0e574` |

The base images are the outputs of the *Base iVAPS+AutoEPAP* package. v19 is the output of the
*Col Pallete* package (`from_v17_roof/`): menu order, Learn Targets, Roof 12cmH2O and Col. Palette.
This file describes the base variant; section 11 lists what differs in the other one. Section 12
is a single table of every address that belongs to Permode, old and new.

## Input images and credit (added 2026-12-12)

The variant `.` of this patch starts from the base image of this collection, not from a factory image, and
`apply_patch.py` refuses any input whose SHA-1 is not the expected one. From a factory image the path is:

| Step | Model | SHA-1 |
|---|---|---|
| factory SX567-0401 image (not distributed here) | | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* | ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | ASV | `63991dced649e5eee402c4c9e152b6768c502b27` |
| + package *Base iVAPS+AutoEPAP* | ForHer | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| + this patch, variant `.` | ForHer | `dbd5df4f7fdf57636968dd774000fe0f027f6690` |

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
| `patch.json` | The patch: 6 regions (180 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/permode_code.bin` | 160 bytes of code injected at `0x080FCD88` |
| `payload/permode.lst`, `payload/permode.sym` | Disassembly and symbol map of the payload |
| `src/permode.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload for the two variants and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pairs |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_permode.py` | Runs the patched code of an image in Unicorn (section 8.2) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8 |
| `from_v19/` | The other variant: `patch.json`, `apply_patch.py`, `payload/` (section 11) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1 (ASV or ForHer), checks that every patched site holds
the expected bytes, writes the new bytes, recomputes the block checksum and checks the SHA-1 of the
result. If anything does not match, nothing is written. For the v19 images use the
`apply_patch.py` inside `from_v19/`.

## 3. Background

### 3.1 The therapy screen is a set of pages

The round dial, the bar and the data rows are not three widgets of one screen. Each is a **page**
of the menu controller, like Home, My Options or Settings, and the controller shows one page at a
time.

A therapy page is an object of the class whose method table is at `0x080F5980` (constructor
`0x08067480`). The fields that matter here:

| Offset | Field |
|---|---|
| `+0x20` | page id (byte): 8 = round dial, 9 = bar, 10 = bar and data rows |
| `+0x2C` | previous therapy page (the page itself on the first one) |
| `+0x30` | next therapy page (the page itself on the last one) |

The constructor links every therapy page it creates at the end of a list whose head and tail
pointers are in RAM at `0x6800BB60` and `0x6800BB64`:

```
080674AC  5e 48        ldr     r0, [pc, #0x178]   ; [0x08067628] = 0x6800BB60
080674AE  01 68        ldr     r1, [r0]
080674B0  19 b9        cbnz    r1, #0x80674ba
080674B2  04 60        str     r4, [r0]
080674B4  e4 62        str     r4, [r4, #0x2c]
080674B6  24 63        str     r4, [r4, #0x30]
080674B8  04 e0        b       #0x80674c4
080674BA  41 68        ldr     r1, [r0, #4]
080674BC  e1 62        str     r1, [r4, #0x2c]
080674BE  24 63        str     r4, [r4, #0x30]
080674C0  41 68        ldr     r1, [r0, #4]
080674C2  0c 63        str     r4, [r1, #0x30]
080674C4  44 60        str     r4, [r0, #4]
```

The list is used in three places:

| Routine | Use |
|---|---|
| `0x080674CA` (method 9 of the class, key handler) | turning the dial on a therapy page: keys 5 and 8 go to the previous page, 6 and 9 to the next, by sending the message "go to page *id*" |
| `0x08067510` (method 11) | the page counter in the title ("1/2"): number of pages = tail id − head id + 1, position = own id − head id + 1 |
| `0x0806761E` | returns the head of the list |

`0x0806762C` blocks the dial navigation (and makes the counter show one page) while variable
`0x02AB` is 0 and variable `0x0216` is 1. In the emulator that is the case outside the clinical
menu: the bar page then shows no counter and the dial does not reach the data page (`screens/02`).

The menu controller keeps one pointer per page id, at `controller + 0x3C + 4 × id`: `+0x5C` for the
round page, `+0x60` for the bar page, `+0x64` for the data page.

### 3.2 Which pages exist: the style bitmask

All pages are created once, at start-up, by `gui_create_menus` (`0x08061434`). Before each of the
four therapy pages it reads a bitmask, the *therapy screen style*, and skips the page whose bit is
clear:

| Bit | Page | Read at | Test after the read | Pointer stored at |
|---|---|---|---|---|
| 0 | round dial (id 8) | `0x08062C64` | `lsls r0, r0, #0x1f` | `controller + 0x5C` |
| 1 | bar (id 9) | `0x08062ED4` | `lsls r0, r0, #0x1e` | `controller + 0x60` |
| 2 | bar and data rows (id 10) | `0x0806317E` | `lsls r0, r0, #0x1d` | `controller + 0x64` |
| 3 | Ti / I:E | `0x08063318` | `lsls r0, r0, #0x1c` | — |

In the factory firmware the four reads are `movs r0, #0xc` / `bl 0x08066F9E`: entry 12 of a table
of device-wide settings. The value is one per product, not per mode (the notes of the first
version give 1, round dial only, for the single-pressure devices and 6, bar and data, for the
bilevel devices). A page that is not created does not exist for the rest of the session. That is
why the factory layout does not depend on the mode.

Factory bytes of the four reads, for reference (they are not in the input images of this patch):

| Read at | Factory instruction |
|---|---|
| `0x08062C64` | `04f09bf9` = `bl 0x08066F9E` |
| `0x08062ED4` | `04f063f8` = `bl 0x08066F9E` |
| `0x0806317E` | `03f00eff` = `bl 0x08066F9E` |
| `0x08063318` | `03f041fe` = `bl 0x08066F9E` |

### 3.3 How a page gets on display

The id of the page on display is variable `0x01BC` (and the selected item of that page is variable
`0x01BD`). The therapy screen is opened by the message "go to the therapy screen", whose handler
(`0x08063C52`) writes the id of the **head** of the list of therapy pages:

```
08063C52  80 b5        push    {r7, lr}
08063C54  03 f0 e3 fc  bl      #0x806761e
08063C58  90 f8 20 10  ldrb.w  r1, [r0, #0x20]
08063C5C  4f f4 de 70  mov.w   r0, #0x1bc
08063C60  03 f0 0d f9  bl      #0x8066e7e
```

On every pass of the user-interface loop (`0x08079DAE`) the menu controller update (`0x0806E2E8`)
reads variable `0x01BC`; if it differs from the page on display it hides the old page, shows the
new one and redraws:

```
0806E2E8  2d e9 f0 41  push.w  {r4, r5, r6, r7, r8, lr}
0806E2EC  04 46        mov     r4, r0
0806E2EE  0d 46        mov     r5, r1
0806E2F0  16 46        mov     r6, r2
0806E2F2  4f f4 de 70  mov.w   r0, #0x1bc
```

followed, in the base images, by `bl 0x08066FC6` (`variable_get_by_id`) at `0x0806E2F6`. r4 holds
the controller for the rest of the routine.

### 3.4 The first version of Permode (per boot), already in the input images

The first version replaced the target of the four style reads by a 32-byte routine that returns
the bitmask from the mode (variable MOP, id `0x020D`). In the input images of this patch it is at
`0x080FCF98`:

```
080FCF98  00 b5        push    {lr}
080FCF9A  40 f2 0d 20  movw    r0, #0x20d
080FCF9E  46 f6 c7 73  movw    r3, #0x6fc7
080FCFA2  c0 f6 06 03  movt    r3, #0x806
080FCFA6  98 47        blx     r3
080FCFA8  03 28        cmp     r0, #3
080FCFAA  03 d3        blo     #0x80fcfb4
080FCFAC  0b 28        cmp     r0, #0xb
080FCFAE  01 d0        beq     #0x80fcfb4
080FCFB0  06 20        movs    r0, #6
080FCFB2  00 bd        pop     {pc}
080FCFB4  01 20        movs    r0, #1
080FCFB6  00 bd        pop     {pc}
```

It calls `variable_get_by_id(0x20D)` (`0x08066FC7` with the Thumb bit) and returns 1 for the modes
0, 1, 2 and 11, and 6 for the others:

| MOP | Mode | Layout |
|---|---|---|
| 0 | CPAP | round dial |
| 1 | AutoSet | round dial |
| 2 | APAP | round dial |
| 3 | S | bar + data |
| 4 | ST | bar + data |
| 5 | T | bar + data |
| 6 | VAuto | bar + data |
| 7 | ASV | bar + data |
| 8 | ASVAuto | bar + data |
| 9 | iVAPS | bar + data |
| 10 | PAC | bar + data |
| 11 | AutoSet For Her | round dial |

The four reads in the input images:

```
08062C64  9a f0 98 f9  bl      #0x80fcf98
08062ED4  9a f0 60 f8  bl      #0x80fcf98
0806317E  99 f0 0b ff  bl      #0x80fcf98
08063318  99 f0 3e fe  bl      #0x80fcf98
```

(Other builds of the same first version have the routine at `0x080FFFDC`, or an older form that
reads the mode from RAM `0x200104A2` without a call; `Permode/Permode.zip` in the project root
keeps those images and their notes. The images this patch applies to all have it at `0x080FCF98`.)

**Why it needs a restart.** The routine runs only where the bitmask is read, i.e. inside
`gui_create_menus`, once, at start-up. It decides which pages are *created*. After a mode change
the pages of the other layout simply do not exist, so there is nothing to show until the next
start-up builds the other set.

**The earlier attempts at a live version** (described in `Permode.zip`) built everything and then
switched the visibility of the three objects on every frame, treating them as widgets of one
screen. On the device they left a black rectangle or hung the user interface, and that line was
closed. This patch does not show or hide anything itself; it works on the page list and the page
variable of section 3.1 and 3.3 and leaves the showing and hiding to the controller.

## 4. What the patched firmware does

1. **All three pages are always created.** The four style reads now go to `permode_tss`, which
   returns 7 (round dial, bar, data). Bit 3 stays clear, as in the first version, so the Ti / I:E
   page is still not created.
2. **The list of therapy pages follows the mode.** On every pass of the user-interface loop,
   `permode_page` reads the mode and makes the list contain only the pages of that mode's layout:
   the round page alone, or the bar page followed by the data page. Head, tail and the previous /
   next links are rewritten only when they differ from what the mode asks for. Since "go to the
   therapy screen" opens the head of the list, therapy opens on the right page; since the dial
   walks the list, it cannot reach a page of the other layout; since the counter is computed from
   head and tail, it shows 1/2 and 2/2 on the bar layout and nothing on the round one, as before.
3. **A therapy page of the wrong layout is replaced.** If the page on display is a therapy page
   that does not belong to the current mode's layout, `permode_page` writes the id of the first
   page of the right layout to the page variable (and 0 to the item variable) and returns it. The
   controller then changes page by its normal path, the one it uses for any page change.

Nothing else changes. Pages other than the three therapy pages are never touched, the page objects
are the factory ones, and the first-version routine at `0x080FCF98` stays in the image, without
callers.

## 5. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`. Every change
is in the code block.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x08062C64` | 4 | `hook_style_round` | `9af098f9` | `9af090f8` |
| `0x08062ED4` | 4 | `hook_style_bar` | `9af060f8` | `99f058ff` |
| `0x0806317E` | 4 | `hook_style_data` | `99f00bff` | `99f003fe` |
| `0x08063318` | 4 | `hook_style_ti_ie` | `99f03efe` | `99f036fd` |
| `0x0806E2F6` | 4 | `hook_page_read` | `f8f766fe` | `8ef08ffd` |
| `0x080FCD88` | 160 | `payload_code` | `ff` × 160 | `payload/permode_code.bin` |

Plus the checksum of the code block (section 7).

### 5.1 The four style reads

```
08062C64  9a f0 98 f9  bl      #0x80fcf98       ->   08062C64  9a f0 90 f8  bl      #0x80fcd88
08062ED4  9a f0 60 f8  bl      #0x80fcf98       ->   08062ED4  99 f0 58 ff  bl      #0x80fcd88
0806317E  99 f0 0b ff  bl      #0x80fcf98       ->   0806317E  99 f0 03 fe  bl      #0x80fcd88
08063318  99 f0 3e fe  bl      #0x80fcf98       ->   08063318  99 f0 36 fd  bl      #0x80fcd88
```

Only the target of each `bl` changes. The instruction before (`movs r0, #0xc`) and the bit test
after are the factory ones.

### 5.2 The page read

```
0806E2F2  4f f4 de 70  mov.w   r0, #0x1bc
0806E2F6  f8 f7 66 fe  bl      #0x8066fc6       ->   0806E2F6  8e f0 8f fd  bl      #0x80fce18
0806E2FA  07 46        mov     r7, r0
```

`permode_page_hook` (`0x080FCE18`) first calls what the `bl` called before, so it returns what
that returned unless a therapy page has to be replaced. The routine around it is not changed.

## 6. The payload

`payload/permode_code.bin` is 160 bytes at `0x080FCD88`–`0x080FCE27`.

### 6.1 Where it is

The factory image ends at `0x080FCD17`; `0x080FCD18`–`0x080FCF97` is erased in the factory image
and lies below the airbreak-plus payload area, outside its list of code caves for firmware 0401
and outside the ranges reserved for the other packages of this folder. The Col. Palette package
uses `0x080FCD18`–`0x080FCD87`; this payload starts right after it in both variants, so the two
packages do not depend on each other. After this patch `0x080FCE28`–`0x080FCF97` (368 bytes) is
still erased.

| Symbol | Address | Size |
|---|---|---|
| `permode_tss` | `0x080FCD88` | 4 |
| `permode_page` | `0x080FCD8C` | 136, then one literal (to `0x080FCE17`) |
| `permode_page_hook` | `0x080FCE18` | 14, then 2 bytes of padding |

### 6.2 `permode_tss`

```
080FCD88  07 20        movs    r0, #7
080FCD8A  70 47        bx      lr
```

### 6.3 `permode_page_hook`

```
080FCE18  08 b5        push    {r3, lr}
080FCE1A  6a f7 d4 f8  bl      #0x8066fc6
080FCE1E  21 46        mov     r1, r4
080FCE20  ff f7 b4 ff  bl      #0x80fcd8c
080FCE24  08 bd        pop     {r3, pc}
080FCE26  00 bf        nop
```

Entered with r0 = `0x1BC` and r4 = the menu controller. It reads the page variable through the
previous target of the hooked `bl` (here `variable_get_by_id`), then calls
`permode_page(page, controller)` and returns its result in r0, which is where the caller expects
the page id.

### 6.4 `permode_page`

```
080FCD8C  f8 b5        push    {r3, r4, r5, r6, r7, lr}
080FCD8E  d1 e9 17 57  ldrd    r5, r7, [r1, #0x5c]
080FCD92  4c 6e        ldr     r4, [r1, #0x64]
080FCD94  06 46        mov     r6, r0
080FCD96  15 b9        cbnz    r5, #0x80fcd9e
080FCD98  35 46        mov     r5, r6
080FCD9A  28 46        mov     r0, r5
080FCD9C  f8 bd        pop     {r3, r4, r5, r6, r7, pc}
080FCD9E  00 2f        cmp     r7, #0
080FCDA0  fa d0        beq     #0x80fcd98
080FCDA2  40 f2 0d 20  movw    r0, #0x20d
080FCDA6  6a f7 0e f9  bl      #0x8066fc6
080FCDAA  02 28        cmp     r0, #2
080FCDAC  2e dd        ble     #0x80fce0c
080FCDAE  0b 28        cmp     r0, #0xb
080FCDB0  2c d0        beq     #0x80fce0c
080FCDB2  6c bb        cbnz    r4, #0x80fce10
080FCDB4  3c 46        mov     r4, r7
080FCDB6  3d 46        mov     r5, r7
080FCDB8  16 4b        ldr     r3, [pc, #0x58]   ; [0x080FCE14] = 0x6800BB00
080FCDBA  1a 6e        ldr     r2, [r3, #0x60]
080FCDBC  aa 42        cmp     r2, r5
080FCDBE  08 d1        bne     #0x80fcdd2
080FCDC0  5a 6e        ldr     r2, [r3, #0x64]
080FCDC2  a2 42        cmp     r2, r4
080FCDC4  05 d1        bne     #0x80fcdd2
080FCDC6  2a 6b        ldr     r2, [r5, #0x30]
080FCDC8  a2 42        cmp     r2, r4
080FCDCA  02 d1        bne     #0x80fcdd2
080FCDCC  e2 6a        ldr     r2, [r4, #0x2c]
080FCDCE  aa 42        cmp     r2, r5
080FCDD0  05 d0        beq     #0x80fcdde
080FCDD2  c3 e9 18 54  strd    r5, r4, [r3, #0x60]
080FCDD6  c5 e9 0b 54  strd    r5, r4, [r5, #0x2c]
080FCDDA  c4 e9 0b 54  strd    r5, r4, [r4, #0x2c]
080FCDDE  a6 f1 08 03  sub.w   r3, r6, #8
080FCDE2  02 2b        cmp     r3, #2
080FCDE4  d8 d8        bhi     #0x80fcd98
080FCDE6  95 f8 20 50  ldrb.w  r5, [r5, #0x20]
080FCDEA  b5 42        cmp     r5, r6
080FCDEC  d4 d0        beq     #0x80fcd98
080FCDEE  94 f8 20 30  ldrb.w  r3, [r4, #0x20]
080FCDF2  b3 42        cmp     r3, r6
080FCDF4  d0 d0        beq     #0x80fcd98
080FCDF6  29 46        mov     r1, r5
080FCDF8  4f f4 de 70  mov.w   r0, #0x1bc
080FCDFC  6a f7 3f f8  bl      #0x8066e7e
080FCE00  00 21        movs    r1, #0
080FCE02  40 f2 bd 10  movw    r0, #0x1bd
080FCE06  6a f7 3a f8  bl      #0x8066e7e
080FCE0A  c6 e7        b       #0x80fcd9a
080FCE0C  2c 46        mov     r4, r5
080FCE0E  d3 e7        b       #0x80fcdb8
080FCE10  3d 46        mov     r5, r7
080FCE12  d1 e7        b       #0x80fcdb8
080FCE14  00 bb 00 68
```

In C (`src/permode.c`):

```c
int permode_page(int page, u8 *ctl)
{
	struct page *round = PAGE_SLOT(ctl, ID_ROUND);   /* controller + 0x5C */
	struct page *bar = PAGE_SLOT(ctl, ID_BAR);       /* controller + 0x60 */
	struct page *data = PAGE_SLOT(ctl, ID_DATA);     /* controller + 0x64 */
	struct page *first, *last;
	int mode;

	if (!round || !bar)
		return page;                 /* only one layout exists: nothing to choose */

	mode = fw_variable_get(VAR_MODE);
	if (mode < 3 || mode == 11) {        /* CPAP, AutoSet, APAP, AutoSet For Her */
		first = last = round;
	} else {                             /* S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC */
		first = bar;
		last = data ? data : bar;
	}

	if (RING->head != first || RING->tail != last || first->next != last || last->prev != first) {
		RING->head = first;
		RING->tail = last;
		first->prev = first;
		first->next = last;
		last->prev = first;
		last->next = last;
	}

	if (page >= ID_ROUND && page <= ID_DATA && page != first->id && page != last->id) {
		page = first->id;
		fw_variable_set(VAR_PAGE, page);
		fw_variable_set(VAR_ITEM, 0);
	}
	return page;
}
```

If a page could not be created at start-up (no memory), the routine degrades instead of failing:
without the round page or without the bar page it does nothing; without the data page the bar
layout has one page.

### 6.5 Firmware functions and data used

| Address | Name | Use |
|---|---|---|
| `0x08066FC6` | `variable_get_by_id` | read the mode (`0x020D`); in the base variant also the page variable |
| `0x08066E7E` | `variable_set_by_id` | write the page (`0x01BC`) and item (`0x01BD`) variables |
| `0x6800BB60`, `0x6800BB64` | head and tail of the list of therapy pages (RAM) | rewritten for the mode |
| `controller + 0x5C / 0x60 / 0x64` | the three therapy pages | read |
| page `+0x20`, `+0x2C`, `+0x30` | id, previous, next | id read; links rewritten for the mode |

## 7. Checksums

The image has three blocks, each ending with a big-endian CRC-16/CCITT-FALSE of the rest of the
block. `apply_patch.py` recomputes them. Only the code block changes.

| Block | Range | ASV | ForHer |
|---|---|---|---|
| boot | `0x08000000`–`0x08003FFF` | unchanged | unchanged |
| configuration | `0x08004000`–`0x0803FFFF` | unchanged | unchanged |
| code | `0x08040000`–`0x080FFFFF` | `54fa` → `4a86` | `54fa` → `4a86` |

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 Emulator (screenshots in `screens/`)

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses. The emulator starts therapy with the power key and draws the therapy pages. **Each row
group below is one run, i.e. one start-up of the image: the mode is changed in the clinical menu
and therapy is started again without restarting.** All runs listed ended without a fault.

| Run | Image | Step | Result |
|---|---|---|---|
| 1 (control) | ASV base, first version | therapy in ASV (factory default mode) | bar page "ASV, PS" (`screens/00`) |
| 1 | | stop; clinical menu → Settings → Mode → AutoSet; therapy again | **still the bar page**, now labelled AutoSet, counter 1/2 (`screens/08`); the dial goes to the data page 2/2 (`screens/09`). This is the behaviour the patch removes. |
| 2 | ASV base + patch | therapy in ASV | bar page (`screens/01`), pixel for pixel the same as the control |
| 2 | | dial, outside the clinical menu | stays on the bar page, as in the control (`screens/02`): the factory lock of section 3.1 |
| 2 | | stop; clinical menu → Settings → Mode | Sleep Report (`screens/03`), clinical menu (`screens/04`), Mode page with ASV current (`screens/05`), AutoSet highlighted (`screens/06`), Settings shows Mode AutoSet (`screens/07`) |
| 2 | | therapy again, **no restart** | **round-dial page**, "Pressure 4.0 – 20.0" (`screens/10`); the dial stays on it, no page counter (`screens/11`) |
| 3 | ASV v20 | the same steps as run 2 | the same screens, pixel for pixel (`screens/12`) |
| 4 | ASV base + patch | clinical menu → Mode → AutoSet; therapy | round-dial page (`screens/18`) |
| 4 | | stop; Settings → Mode → ASV (`screens/19`); therapy again, **no restart** | **bar page**, counter 1/2 (`screens/20`); dial → data page 2/2 with Leak, RR, MV, Vt, TgMV (`screens/21`); dial again → stays on 2/2 (`screens/22`); dial back → bar page 1/2 (`screens/23`) |
| 5 | ForHer base + patch | therapy in AutoSet For Her (factory default mode) | round-dial page (`screens/13`) |
| 5 | | stop; clinical menu → Settings → Mode → PAC (`screens/14`, `screens/15`); therapy again, **no restart** | **bar page** "PAC, PS", counter 1/2 (`screens/16`); dial → data page 2/2 (`screens/17`) |

Up to the mode change, the ten screens captured in runs 1, 2 and 3 are identical pixel for pixel:
with the three pages created, the bar layout looks and behaves as it does with two.

Values read at the end of the runs (the counters are the number of times the first instruction of
each routine was executed; head and tail are RAM `0x6800BB60` and `0x6800BB64`):

| Run | Final mode | `permode_tss` | `permode_page` | Head / tail of the list |
|---|---|---|---|---|
| 1 (control) | AutoSet | 0 | 0 | two pages (bar, data), as built at start-up |
| 2 | AutoSet | 4 | 1371 | the same page (round) |
| 3 | AutoSet | 4 | 1371 | the same page (round) |
| 4 | ASV | 4 | 1569 | two pages (bar, data) |
| 5 | PAC | 4 | 1148 | two pages (bar, data) |

`permode_tss` runs four times, at start-up (once per style read); `permode_page` runs once per
pass of the user-interface loop.

### 8.2 Unit test (`tools/unit_test_permode.py`)

```
python tools/unit_test_permode.py <image> [<image> ...]
```

Runs code of the image itself in Unicorn, with stubs only for `variable_get_by_id`,
`variable_set_by_id` and, in the images that have Learn Targets, the previous target of the page
read.

1. **Style reads**: the real `bl` at each of the four reads, for the twelve modes. A patched image
   returns 7 every time and does not read the mode. An input image returns 1 for the modes 0, 1, 2,
   11 and 6 for the others (the first version). The stock image calls the factory read.
2. **Page read**: the real instructions `0x0806E2F2`–`0x0806E2F9` with r4 pointing at a fake
   controller holding three fake therapy pages, for 12 modes × 6 page ids (0, 5, 8, 9, 10, 15) ×
   3 initial states of the list (factory order, round only, bar + data): 216 cases. Checked in
   each: head, tail and links after the call; the page returned; the variables written (none, or
   page and item when a therapy page of the wrong layout is on display); nothing else of the pages
   or of the controller written; r4–r11 and sp preserved.
3. **Degraded cases**: no round page, no bar page (nothing done, mode not read); no data page
   (bar layout of one page).

Result on the stock image, on the ASV base image and on the four patched images: all passed.

### 8.3 Package checks

- `apply_patch.py`: each variant applied to its two inputs gives the output images byte for byte,
  and `--revert` gives the inputs back.
- `src/build_payload.py`: the payload rebuilt from `src/permode.c` is identical to
  `payload/permode_code.bin` in both variants, and the five hook instructions computed from the
  symbol addresses equal those in each `patch.json`.
- `tools/check_stack.py`: for each variant and model it finds the chain of packages behind the
  input image by SHA-1 (down to the stock image) and checks that no region of this patch touches
  an injected block of any of them, that nothing of this patch lies in the airbreak-plus payload
  area, in the other airbreak-plus code caves for 0401 or in the ranges reserved for the other
  packages, that the injected code replaces erased flash only, and that the five hooks branch into
  the injected code. All passed. The sites that another package also wrote are the expected ones:
  the four style reads (pointed at the first-version routine by the base package) and, in the v19
  variant, the page read (hooked by Learn Targets, section 11).
- `tools/check_readme.py`: the addresses and bytes quoted in this file match the images.

### 8.4 Not tested

- A real device. No image was written to hardware. The earlier live attempts failed on hardware
  after looking plausible on paper, so the emulator result is evidence, not a guarantee.
- The modes other than the ones in section 8.1 on screen. The rule is one comparison on the mode
  number and was tested for the twelve modes as a unit (section 8.2).
- A mode change while a therapy page is on display. The menus do not allow it (the mode is changed
  in Settings, which is another page); the unit test covers it (a therapy page of the wrong layout
  is replaced).
- Start-up with less free memory than in the emulator. Three therapy pages are now created
  instead of one or two.

## 9. Notes

- With three pages always created, the device uses a little more of the user-interface heap from
  start-up on (one or two more page objects and their items).
- The bar layout keeps its two pages and the dial navigation between them, with the factory lock
  (section 3.1).
- The first-version routine at `0x080FCF98` is left in place, unreferenced. It is inside the range
  that the base package reserved for it; nothing of this patch is written there.
- Reverting this patch gives back the first version (layout chosen at start-up).

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (GCC 12.2 was used). It compiles `src/permode.c`
with `-mcpu=cortex-m4 -mthumb -Os -ffreestanding -nostdlib`, `.text` at `0x080FCD88` and the
firmware functions as absolute symbols, once per variant, and compares the result with the stored
payload and with the hook bytes of each `patch.json`.

## 11. The other variant (`from_v19/`)

The v19 images contain the Learn Targets package, which already hooks the same page read: there
the `bl` at `0x0806E2F6` goes to `lt_page_var_hook` (`0x08057C14`), and the page limit two
instructions below is 17 instead of 15. `permode_page_hook` therefore calls `lt_page_var_hook`
instead of `variable_get_by_id`, so both hooks stay in effect: Learn Targets decides first, then
Permode looks at the therapy pages only.

| | `.` | `from_v19/` |
|---|---|---|
| `0x0806E2F6` before | `f8f766fe` (`bl 0x08066FC6`) | `e9f78dfc` (`bl 0x08057C14`) |
| `0x0806E2F6` after | `8ef08ffd` (`bl 0x080FCE18`) | `8ef08ffd` (`bl 0x080FCE18`) |
| first call inside `permode_page_hook` (`0x080FCE1A`) | `bl 0x08066FC6` | `bl 0x08057C14` |
| `payload/permode_code.bin` | SHA-1 `97c2f352…` | SHA-1 `18d24353…` (3 bytes differ) |
| Code-block checksum | section 7 | ASV and ForHer: `a8ed` before, `85cd` after |

Learn Targets also moves the controller's page pointers to a table; the three inline slots this
patch reads (`+0x5C`, `+0x60`, `+0x64`) keep their pointers there, because that package copies the
inline slots and then overwrites only the first one. The four style reads and everything else are
the same as in the base variant.

## 12. Every Permode address

| Address | What | First version (per boot) | This patch |
|---|---|---|---|
| `0x08062C64` | style read, round page (bit 0) | `bl` retargeted to the per-boot routine | `bl` retargeted to `permode_tss` |
| `0x08062ED4` | style read, bar page (bit 1) | same | same |
| `0x0806317E` | style read, data page (bit 2) | same | same |
| `0x08063318` | style read, Ti / I:E page (bit 3) | same | same |
| `0x080FCF98`–`0x080FCFB7` | per-boot routine (32 bytes) | injected | left in place, no callers |
| `0x0806E2F6` | page read in the menu controller update | — | `bl` retargeted to `permode_page_hook` |
| `0x080FCD88`–`0x080FCE27` | payload (160 bytes) | — | injected |
| `0x080FCD88` | `permode_tss` | — | returns 7 |
| `0x080FCD8C` | `permode_page` | — | list of therapy pages and page on display by mode |
| `0x080FCE18` | `permode_page_hook` | — | entry from `0x0806E2F6` |
| `0x08066F9E` | factory style read (entry 12 of the device-wide settings) | no longer called by the four reads | — |
| `0x08066FC6` | `variable_get_by_id` | called by the per-boot routine (mode) | called by the payload (mode, page) |
| `0x08066E7E` | `variable_set_by_id` | — | called by the payload (page, item) |
| `0x08061434` | `gui_create_menus` (creates the pages at start-up) | contains the four reads | contains the four reads |
| `0x08067480` | therapy page constructor (links the list) | — | not changed; its list is rewritten at run time |
| `0x080674CA`, `0x08067510`, `0x0806761E` | users of the list (dial, counter, head) | — | not changed |
| `0x08063C52` | "go to the therapy screen" (opens the head) | — | not changed |
| `0x0806E2E8` | menu controller update | — | contains the hooked page read |
| `0x6800BB60`, `0x6800BB64` | head and tail of the list (RAM) | — | rewritten for the mode |
| variable `0x020D` | MOP, therapy mode | read at start-up | read on every pass |
| variables `0x01BC`, `0x01BD` | page on display, selected item | — | written when a therapy page is replaced |
