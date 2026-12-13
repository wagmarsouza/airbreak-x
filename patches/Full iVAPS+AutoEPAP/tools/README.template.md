# Full iVAPS + AutoEPAP menu patch for the AirCurve 10 firmware SX567-0401

> **Safety notice.** This is a modification of the firmware of a medical ventilation device.
> The tools in this folder only read one file and write another. Nothing here writes to a device.
> Whether a patched image is ever loaded into a device, and the validation that must come before
> that, is the decision and the responsibility of the device owner. Everything described below was
> exercised in a firmware emulator only; none of it has been run on hardware.

> **One patch for the whole block.** The folder [`with_learn_targets/`](with_learn_targets/README.md) holds this patch
> and the *Learn Targets* patch put together as a single patch, from the base image straight to the image with the
> menu, the block, the live preview and Learn Targets. Its output is byte for byte the one of the two patches applied
> in sequence. Use it unless the two steps are wanted separately.

## 1. What this patch is

The patch takes one of two already-modified firmware images (the "base images") and produces the
corresponding final image (the "patched image"). It collects, in one step, every change made between
those two points: the order of the iVAPS therapy menu, the placement of Height and Height Units, the
drawing and selection of Target Va with its three derived read-outs as one block, the format of
three values, and the live preview of the derived read-outs while Target Va is edited.

{{SHA_TABLE}}

"ASV" and "ForHer" are the two variants of the base image (see the file names). The patch is
byte-for-byte the same for both: same addresses, same original bytes, same new bytes. Only one of
the block checksums (section 7) ends up different, because the two images differ elsewhere in that
block.

All addresses in this document are flash addresses. The image is loaded at `0x08000000`, so
file offset = address - `0x08000000`. The image is 1,048,576 bytes. Code is ARM Thumb-2
(STM32F407, Cortex-M4).

The patched images of this patch are the input of the separate Learn Targets patch in
`..\Learn Targets\`. The order of application is: base image, this patch, then Learn Targets.

## 2. What the base images already contain, and what this patch adds

The base images are not stock firmware. Compared with the stock SX567-0401 image (SHA-1
`a348127fe65613e53b9f88a719a8a60c1ba4767d`), the ASV base differs in 51,782 bytes and the ForHer
base in 58,441 bytes. According to the project records, that earlier work, done with the
airbreak-plus patch framework, is what provides the iVAPS therapy mode, the Auto EPAP setting and
the custom-menu framework. This patch does not add, remove or modify any of it. What can be stated
from the images:

- The custom-menu framework is present in the base images at `0x080FF228`-`0x080FF5CF`. It includes
  five section stubs (section 3 of this document), the routine `custom_menu_hook_common` at
  `0x080FF33C`, and a pointer at `0x080FF240` to the registry of custom menu items at `0x0806377E`.
- The registry in the base images already lists every custom item this document talks about:
  Height, MV, Vt, Vt/kg, Height Units, Auto EPAP, and the EPAP minimum and maximum (table in
  section 5.3). The patch changes one byte of one record.
- This patch changes 1,216 bytes. They are confined to: one byte of a variable descriptor, one
  label string, fourteen instruction sites in the menu builder and in the list drawing and editing
  code, one registry byte, 1,182 bytes of new code written into erased flash (three areas of former
  font storage that the base's font repack freed), and two block checksums. Section 6 lists every one of them. No other byte differs between
  a base image and its patched image.

Whether Auto EPAP pressure control behaves correctly is therefore a property of the base images
and was not examined here. The emulator tests of this patch show the Auto EPAP item in its place
and switching to On (section 9); they do not exercise pressure control.

## 3. How the menu is built (background needed to read the changes)

**List and items.** A menu page is a scrollable *list* object. The function `gui_create_menus`
(`0x08061434`) builds the clinical pages by creating one *item* object after another and appending
each to the list with `scrollbar_add_item(list, item)` (`0x08064E8C`). There is no table of
positions: an item's place on screen is the place of its append call in that function.

**Custom items.** The framework in the base images adds items without rewriting the builder. One
stock `bl scrollbar_add_item` per menu *section* is replaced by a `bl` to a two-instruction
*section stub*, `movs r2, #section ; b custom_menu_hook_common`. `custom_menu_hook_common(list, item,
section)` first performs the displaced append and then walks the *registry*, creating and appending
every registry item whose section number matches. A registry record is 8 bytes:
`{ u8 section, u8 flags, u16 variable_id, u32 mode_mask }`, and a record of `0xFF` bytes ends the
list. The flags say how to build the item (bit 0: numeric item, bit 3: show its unit). The mode mask
says in which therapy modes the item is visible; bit 31 tells the framework to leave the item's
visibility alone.

The consequence used throughout this patch: **the custom items of a section appear immediately
after whichever stock item's append call carries that section's stub.** Moving a block of custom
items means moving one `bl`.

The section stubs in the base images:

{{DIS base 0x080FF228 0x080FF23C}}

**Item object.** The fields this patch reads: `+0x00` pointer to the item's table of methods
(*vtable*), `+0x08` state (0 normal, 1 focused, 2 being edited), `+0x0A` variable id, `+0x18` (numeric
items) the cached value that the row draws. The vtable of a numeric item is `0x080F2BB8`.

**List object.** The fields this patch reads: `+0x00` vtable (`0x080F5940` for the scrollable list),
`+0x08` array of item pointers, `+0x0C` item count, `+0x14` index of the selected item.

**Variables.** Settings and read-outs are numbered *variables*. Those that matter here:

| Variable id | On-screen name | Role |
|---|---|---|
| `0x20D` | Mode | therapy mode |
| `0x02F`, `0x030` | Height | patient height in cm / in inches |
| `0x1EC` | Target Pt Rate | iVAPS target patient rate |
| `0x1ED` | Target Va | iVAPS target alveolar ventilation |
| `0x14C`, `0x14D`, `0x14E` | MV, Vt, Vt/kg | read-outs derived from Target Va ("derived rows" below) |
| `0x237` | Auto EPAP | custom setting from the base image |
| `0x1F2`, `0x1F3` | EPAP minimum, EPAP maximum | custom settings from the base image |
| `0x213` | Mask | last stock item of the therapy section |
| `0x22A` | Temp. Units | Configuration section |
| `0x219` | Height Units | custom item in the Configuration section |

## 4. What the patched menu does

iVAPS therapy page, from the top: **Mode, Height, Target Pt Rate, Target Va, MV, Vt, Vt/kg,
Auto EPAP, the EPAP items**, then the stock items in their stock order, ending with Mask. In the
base images the custom items (Height, MV, Vt, Vt/kg, Auto EPAP, EPAP minimum, EPAP maximum) all sat
together at the bottom, after Mask.

Configuration page: **Height Units directly after Temp. Units.** In the base images it was the last
entry, after the About button.

The block Target Va / MV / Vt / Vt/kg behaves as one unit, as on the SX584 firmware versions
0202 and 0204 that served as the reference:

- no divider line is drawn between its four rows; the lines above Target Va and below Vt/kg stay;
- the dial stops on Target Va and then goes straight to Auto EPAP; it does not stop on MV, Vt or
  Vt/kg, which remain visible;
- when Target Va is selected, the selection bar at the left margin spans all four rows, and the list
  scrolls so that the whole block is on screen;
- while Target Va is being edited, MV, Vt and Vt/kg show, at every dial step, the values that the
  pending Target Va would give. Confirming keeps them; cancelling returns them to the stored values.

Value formats: Target Va shows its unit (`5.2L/min`), Target Pt Rate shows no decimal (`15`), and
the label reads `Auto EPAP`.

## 5. The changes, feature by feature

Each feature below lists the instruction sites it changes, with the disassembly before and after,
and the code it adds. In the before/after listings, lines marked `<== changed` contain patched
bytes. The complete byte table is in section 6 and the new code is listed in full in `listing/injected_code.lst`.

### 5.1 Therapy block directly after Target Va

In the base images the therapy section stub (section 0) is called from the append of Mask, so the
custom therapy items land after Mask. The patch moves the stub call to the append of Target Va and
puts the stock call back at Mask.

{{SITE 0x080620AC 0x080620C2}}

(The first changed line, at `0x080620AC`, belongs to the value-format feature, section 5.6.)

{{SITE 0x08062406 0x08062418}}

### 5.2 Height Units directly after Temp. Units

Same technique for the Configuration section (section 4). The stub call moves from the append of the
page's last item, a button built by `0x08065604` with string 3 ("About"), to the append of Temp. Units.

{{SITE 0x0806280E 0x0806281E}}

{{SITE 0x080628CE 0x080628D6}}

### 5.3 Height second

Height is the first record of the registry and belonged to section 0, so it travelled with the
therapy block and would have appeared after Target Va. To place it second without moving anything
else, the patch gives it a section of its own:

1. a sixth section stub, for section 5, is written into erased flash. It is far from the framework
   code, so its branch to the hook is the 4-byte form (the base's own stubs use the 2-byte form):

{{DIS patched 0x080998CC 0x080998D2}}

2. the first registry record's section byte changes from 0 to 5;
3. the stub is called from the append that follows Mode. That append belongs to the stock Height
   item (variable `0x02F`); the custom Height item (variable `0x030`) is therefore appended directly
   after it. The Mode item's own append at `0x08062060` is not touched.

{{SITE 0x0806206E 0x08062082}}

The registry after the patch (the only difference from the base image is the first section byte):

{{REGISTRY_TABLE}}

Flags `0x00` builds the item with `menu_create_text_or_float` (`0x08065D54`) instead of the numeric
constructor. Mode mask `0x00000200` selects a single therapy mode, which the project's variable
notes identify as iVAPS; `0x00000FFF` is every mode. The last record (variable `0x09A`, section 2)
belongs to another page of the base image and plays no part in this patch. Which of the two Height items
is shown when Height Units is set to cm was not looked at in the test records; the recorded screens show `Height 70inches`.

### 5.4 No divider lines inside the block

A list row is framed by the routine at `0x0806D55E`, which draws two horizontal one-pixel lines
with the line primitive `0x0806A2BC`: one along the top of the row and one along the bottom. A
visible divider between two rows is the bottom line of the upper row plus the top line of the lower
row, so both have to be suppressed. The patch redirects the two draw calls to two small gates that
look at the variable id of the row being drawn (`r4` = item):

- top line skipped for MV, Vt, Vt/kg (`0x14C`-`0x14E`);
- bottom line skipped for Target Va (`0x1ED`), MV and Vt (`0x14C`, `0x14D`).

Vt/kg keeps its bottom line and Target Va its top line: those are the edges of the block. Every
other row is drawn exactly as before.

{{SITE 0x0806D580 0x0806D5B6}}

At `0x0806D5A8` the four patched bytes replace `subs r2, r5, #1` and the first half of the
four-byte `pop.w {r3, r4, r5, lr}`. The gate executes both itself and never returns to this
routine, so the bytes from `0x0806D5AC` to `0x0806D5B5` are no longer executed (the disassembler
shows the orphaned second half of the `pop.w` as `ands r0, r7`).

Top gate (`src/divider_top_gate.s`):

{{DIS patched 0x080998D4 0x080998E4}}

Bottom gate (`src/divider_bottom_gate.s`):

{{DIS patched 0x080998E4 0x0809990E}}

### 5.5 Block selection

Three sites in the stock list code are redirected to three entry points in one 260-byte block at
`0x0805F770` (`src/block_selection.s`). The stock visibility predicate `0x0806E4C2` (numeric vtable
slot `+0x2C`) is shared by many callers and is **not** modified; only its use by the dial scan is
wrapped.

*Dial scan and selection.* `0x08064F36` is the list's cursor-move routine: starting from the selected
index it steps by +1 or -1, asks each item whether it is visible, and selects the first visible one
through the list's "select" method (list vtable slot `+0x30`, `0x080653B2`).

{{SITE 0x08064F56 0x08064F72}}

- `stub1` (`0x0805F770`), called in place of the visibility test: runs the stock predicate; if the
  item is visible and is a derived row, answers "skip". In: `r0` = item, `r1` = item vtable. Out: `r0`.
- `stub2` (`0x0805F7D0`), entered instead of the single select call. In: `r4` = list, `r5` = step,
  `r6` = target index, stack as pushed by the cursor-move routine. The stock select method scrolls
  on the assumption that the newly selected item is next to the old one; since the scan can now jump
  three rows, the stub walks to the target one visible item at a time, calling the stock select method
  at each step. It then checks whether derived rows hang below the new selection and, if the last
  one is below the window, scrolls by the difference (`0x0806537A`). It returns to the caller of
  the cursor-move routine. The instructions from `0x08064F66` to `0x08064F6F` are no longer executed.

*Selection bar.* The list background routine `0x0806518C` draws the bar at the left margin with the
height of the selected item.

{{SITE 0x080651B6 0x080651C2}}

- `stub3` (`0x0805F838`): returns the height from the top of the selected item to the bottom of the
  last visible derived row that directly follows it, or the item's own height (`0x0806D47C`) when
  none follows. In: `r0` = selected item, `r4` = list. Out: `r0` = height.

Helpers inside the block: `is_ro` (`0x0805F786`, is this item a derived row), `last_ro`
(`0x0805F7A0`, last visible derived row after the selection), `sel_r7` (`0x0805F82A`, call the
list's select method). Firmware routines called: `0x0806D482` (y position of an item's widget),
`0x0806D47C` (its height), `0x0806537A` (scroll the list by a delta).

### 5.6 Value formats

- **Target Va shows its unit.** The item is created by `menu_create_numeric_var` (`0x0806645C`), whose
  third argument carries item flags; bit 0 means "show the unit". The argument changes from 0 to 1
  (first changed line of the first listing in section 5.1). The variable's descriptor already names
  the unit, L/min.
- **Target Pt Rate without a decimal.** The descriptor record of variable `0x1EC` starts at
  `0x0800817C`; its "decimals" field at `0x08008190` changes from 1 to 0.
- **Label.** The 12-byte string slot at `0x08018934` changes from `AutoEPAP` to `Auto EPAP`
  (both zero-padded). In stock firmware this slot holds a different string; the base images had
  already replaced it.

### 5.7 Live preview while Target Va is edited

A numeric item does not write its variable while it is being edited. It keeps the pending value in
its cache field (`item+0x18`), which is what the row draws, and writes the variable only on confirm.
The methods involved (numeric vtable `0x080F2BB8`): slot `+0x70` = `0x08066488` reloads the cache
from the variable; slot `+0x78` = `0x080664B6` performs one edit step on the cache; slot `+0x40` =
`0x0806629C` is the "update" method, which reloads and redraws if the value changed. `0x0806D512`
sets the item state.

The firmware computes MV, Vt and Vt/kg from Target Va in three routines (`0x080770B4`, `0x080771FA`,
`0x080774A4`), each of which reads the stored Target Va through an accessor call
(`bl 0x0806C9A0`). The patch does not touch them. It adds a relocated copy of each in which that
one call is replaced by `mov r0, r11 ; nop`, so the copy computes from whatever value is in `r11`.
All other calls in the copies are re-encoded to reach the same stock targets.

Three sites are redirected to a 316-byte block at `0x0805F874` (`src/live_preview.s`):

{{SITE 0x08066488 0x08066498}}

- `stub_get` (`0x0805F874`). In: `r0` = variable id, `r4` = item. Out: `r0` = value to cache. If the
  item is a derived row, its parent is a scrollable list, and the list's selected item is Target Va
  in state 2 (being edited), the stub loads the pending Target Va value from that item's cache into
  `r11` and returns the result of the matching copy. In every other case it calls
  `variable_get_by_id` (`0x08066FC6`) exactly as the stock code did. `r11` is saved and restored.

{{SITE 0x080664F6 0x08066500}}

- `stub_step` (`0x0805F8CC`). Performs the displaced call (`0x08066AD0`), and, if the item just
  stepped is Target Va, calls the update method of each derived row that follows it. In: `r4` = item.

{{SITE 0x0806D518 0x0806D528}}

- `stub_state` (`0x0805F8E2`). Entered at the end of the state setter. In: `r4` = item, `r5` = new
  state. Stores the state as the stock code did; if the item is Target Va and it is leaving state 2,
  calls the update method of the derived rows, which now reload from the variables. Ends with the
  displaced `pop {r0, r4, r5, pc}`.

Helpers inside the block: `is_tva` (`0x0805F8FE`), `ro_kind` (`0x0805F918`, 0 or 1/2/3 for
MV/Vt/Vt/kg), `get_list` (`0x0805F932`, parent of an item through `0x0806D370`, accepted only if its
vtable is `0x080F5940`), `refresh_ro` (`0x0805F946`).

The three copies:

| Copy | Address | Bytes | Copied from | Read site replaced | Note |
|---|---|---|---|---|---|
| `COPY_MV` | `0x080975A4` | 126 | `0x080770B4`-`0x0807712B` | `0x080770D8` | the stock routine ends with a branch to a shared epilogue at `0x08077280`; the copy has that epilogue (`add sp, #0xe0 ; pop.w {r4-r10, pc}`) appended instead |
| `COPY_VT` | `0x0805F9B2` | 140 | `0x080771FA`-`0x08077285` | `0x08077230` | |
| `COPY_VK` | `0x0805FA40` | 276 | `0x080774A4`-`0x080775B7` | `0x080774FA` | includes the routine's 4-byte literal; placed at an address with the same alignment so its pc-relative load still reaches it |

No variable is written by any of this code. The only thing that changes is the cached display value
of the three derived rows.

## 6. Every changed byte

Twenty-five regions, 1,250 bytes in all, of which 1,212 differ from the base image (the rest are
bytes inside a region that happen to be equal before and after). Together with the two changed
block checksums (section 7) that is the 1,216 differing bytes. Original and new bytes are identical
for ASV and ForHer.

{{REGION_TABLE}}

### Where the new code goes

The new code is written into three areas that hold font bitmaps in the stock firmware and that the
base's font repack left erased (`0xFF`). They were chosen because the airbreak-plus build, which
produces the base, never places anything there: its allocator fills the area at the end of the
image first and uses freed font storage only for the two payloads that do not fit (ST iBR and
AutoEPAP, both in the first freed area, before the ranges used here). The end-of-image area, where
airbreak-plus keeps a slot for each of its optional payloads, is not touched by this patch.

The three areas, before and after ("in use" means the range contains bytes other than `0xFF`):

{{TAIL_MAP}}

### Coexistence with the other packages

Injected code of the three packages of this folder (the base, this patch, Learn Targets) must never
share flash, and must stay clear of the flash that the airbreak-plus build can assign to its own
payloads. For this patch:

- Every block it injects is written into flash that is erased in the base image, and the patch tool
  refuses to apply if any of those bytes is not `0xFF`. None of the blocks is touched by the Learn
  Targets patch. `..\check_coexistence.py` rebuilds the whole chain from the stock image and checks
  this for all three packages; its report is `..\COEXISTENCE.md`.
- The blocks are outside every payload slot of the airbreak-plus build, enabled or not (previous
  subsection). `..\airbreak-plus_code_caves_0401.diff` removes the three areas from the patcher's
  list of usable flash, so that a later airbreak-plus build cannot allocate them; with the payloads
  of the commit the base was built from, that change leaves the patcher's layout exactly as it was.
- Four sites are written by more than one package, all on purpose: the `Auto EPAP` label string and
  the first registry record (both created by the base and edited here), and the two section-stub
  calls that this patch moves (the base installed them, this patch puts the stock call back). The
  Learn Targets patch later redirects the restored call at Mask to its own code.
- This patch reserves no RAM and allocates nothing: its code works on objects the firmware already
  created.
- It adds no item to any list; it only reorders them. By a count of the append calls and registry
  records, the Settings list of the base image has room for 79 items and receives 78.

## 7. Block checksums

The image is divided into three blocks, which the firmware calls BLX, CCX and CDX. The last two
bytes of each block hold a CRC-16/CCITT-FALSE
(polynomial `0x1021`, initial value `0xFFFF`, no reflection, no final XOR) of the rest of the block,
stored big-endian, so that the CRC over the whole block including those two bytes is zero. In Python:
`binascii.crc_hqx(block_without_last_two_bytes, 0xFFFF)`.

{{CRC_TABLE}}

The patch changes bytes in CCX and CDX, so those two checksums change. BLX is not touched. The CDX
blocks of the ASV and ForHer images are identical before the patch and identical after it, which is
why they share a checksum. `apply_patch.py` recomputes all three and then checks the SHA-1 of the
result.

## 8. Using the patch

Requirements: Python 3, standard library only.

```
python apply_patch.py --list                          list the regions and the expected SHA-1s
python apply_patch.py --check  <image.bin>            say whether an image is a base, a patched image, or neither
python apply_patch.py <base.bin> <patched.bin>        apply
python apply_patch.py --revert <patched.bin> <base.bin>   undo
```

The tool is strict. It refuses to run unless the input has one of the two known SHA-1s, every region
holds exactly the expected original bytes, and the result has the expected SHA-1. It never writes
over its input and never overwrites an existing file unless `--overwrite` is given.

Rebuilding from source instead of applying the stored bytes:

```
python src/rebuild_from_source.py <base.bin> <patched.bin>
```

This assembles the five sources in `src/`, relocates the three stock routines, patches the sites,
fixes the checksums, and refuses to write unless the result has the same SHA-1 as the output of
`apply_patch.py`. It needs the Arm GNU toolchain on the path (`arm-none-eabi-as`, `-ld`, `-objcopy`,
`-nm`; version 12.2 was used) and the Python package `capstone`.

Folder contents:

| Path | What it is |
|---|---|
| `apply_patch.py`, `patch.json` | the patch tool and its data: every region with original and new bytes, the SHA-1s |
| `payload/*.bin` | the eight blocks of new code referenced by `patch.json` |
| `src/*.s` | assembly sources of the new code, commented in English |
| `src/rebuild_from_source.py` | builds the patched image from the sources |
| `src/original_step_scripts/` | the scripts and sources exactly as they were used, one folder per step, in the order the steps were made. Their comments are in Portuguese and they contain absolute paths of the build machine; they are kept as a record and are not needed to use the patch |
| `listing/injected_code.lst` | disassembly of all new code, taken from the patched image |
| `tools/` | `make_patch.py` and `annotations.json` (how `patch.json` was produced), `gen_docs.py` and `README.template.md` (how this file was produced), `verify_docs.py` (checks this file against the images) |

## 9. What was tested, and what was not

All testing was done in a software emulator of the device that runs the firmware image and renders
the LCD (a Linux build and a native Windows build were used), driven by scripted front-panel
sequences, with screen captures compared against reference pictures of the same menu on
devices running the SX584 firmware versions 0202 and 0204. The ASV image starts in iVAPS mode; on the ForHer image
the mode was first switched to iVAPS through the Mode editor. Each feature was tested on the
intermediate image of the step that introduced it, and the final images were then re-tested as
listed last.

- **Order, Height second, Height Units.** The whole menu was walked item by item on both models
  after the two order moves. After the Height step the ASV screen read Mode, Height (70 inches),
  Target Pt Rate, Target Va, MV.
- **No dividers inside the block.** Checked on the ASV image by pixel colour at the three internal
  row boundaries, and by screen capture on ForHer.
- **Block selection** (ASV and ForHer, no CPU fault in any run): two dial steps from Mode land on
  Target Pt Rate; three on Target Va, with the bar spanning the four rows and the whole block on
  screen; four on Auto EPAP; one step back returns to Target Va. Editing Target Va to 5.3 and
  confirming recalculated the derived rows. A sweep of seven steps forward and five back, the Mode
  editor, and navigation with the therapy mode set to ASV were also run.
- **Value formats** (ten runs, then four more on the ForHer image as released at that step): the block,
  Auto EPAP, Target Va edited to 5.3 and confirmed, Target Pt Rate edited to 16 and confirmed,
  Auto EPAP switched to On, and the sweep.
- **Live preview, on the final images** (fifteen runs, no CPU fault): with Target Va pending at 5.3
  the rows showed 7.1 / 473 / 6.9; at 5.4, 7.2 / 480 / 7.0; after confirming 5.4 the values equalled
  the preview; stepping down to 5.1 showed 6.9 / 460 / 6.7; cancelling the edit returned Target Va
  to 5.2 and the rows to 7.0 / 466 / 6.8. Editing Target Pt Rate produced no preview. Block
  selection, EPAP editing and Height editing behaved as before. ForHer: preview, confirm, stepping
  down and cancel gave the same results. With the therapy mode set to ASV, ASVAuto, VAuto, ST and
  PAC the menu was navigated normally.
- **Previous build against present build.** The tests above were run on the previous build of this
  patch, which had the same code at the end of the image instead of in freed font storage (output
  images `7d6839e1b65b1b545c75714de7659bf5fff7c842` and `53d5671ccba5db13b8ccde93d5c93e532790c697`;
  the package that reproduces it is kept in `..\_previous_build_v14_v15\`). The present images were
  compared with it in the emulator through the Learn Targets images built on top of each build:
  19 scripted runs per build on the two models (walks of the Settings list in iVAPS and in ASV mode,
  Target Va editing with live preview, confirm, cancel with Home and a dial sweep over the block,
  therapy start and stop, and the Learn Targets paths), 601 screen captures in all, every one
  identical between the two builds, the therapy and learning state variables equal at the end of
  every run, and no CPU fault in any run.
- **This package.** `apply_patch.py` applied to each base image reproduces the released patched
  image exactly (SHA-1 above); `--revert` reproduces the base image; `rebuild_from_source.py`
  produces the same patched images from the sources.

Not tested or not established:

- Nothing was run on a device. The images have never been flashed.
- Therapy delivery and the behaviour of Auto EPAP pressure control were not part of these tests.
- An inactivity timeout while an item is being edited, and the therapy modes CPAP, S and T, were
  not exercised.
- The test records do not show the menu with Height Units set to cm, nor in a language other
  than English.

## 10. Safety notice

This is firmware for a medical device that supports breathing. A wrong byte can make the device
fail to start or behave incorrectly during therapy. The tools here only produce a file and check
that it is the expected file. Loading it into a device, and establishing first that it is safe to
do so, is entirely the device owner's decision.
