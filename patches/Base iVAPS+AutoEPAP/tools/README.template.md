# Base iVAPS + AutoEPAP patch for the AirCurve 10 firmware SX567-0401 (stock image to base images)

> **Safety notice.** This is a modification of the firmware of a medical ventilation device.
> The tools in this folder only read one file and write another. Nothing here writes to a device.
> The control code this patch injects (AutoEPAP) changes pressure delivery; this document describes
> where that code is and how it is connected, and makes no statement about how it behaves.
> Whether a patched image is ever loaded into a device, and the validation that must come before
> that, is the decision and the responsibility of the device owner.

## 1. What this patch is

The patch turns the stock SX567-0401 image used by this project into either of the two "base
images" on which the other two packages of this folder build. The order of application is:

1. **this patch**: stock image to base image (ASV or ForHer);
2. `..\Full iVAPS+AutoEPAP\`: base image to the menu image;
3. `..\Learn Targets\`: menu image to the Learn Targets image.

{{SHA_TABLE}}

Both models start from the same stock file, so the model has to be named when applying
(`--model ASV` or `--model ForHer`, section 9). In each image {{N_DIFF_ASV}} (ASV) or {{N_DIFF_FH}}
(ForHer) bytes differ from the stock image. `patch.json` describes them as {{N_REGIONS}} regions
totalling {{N_REGION_BYTES}} bytes; the complete list, with the feature each region belongs to, is in
`listing/regions.tsv`.

All addresses in this document are flash addresses. The image is loaded at `0x08000000`, so file
offset = address - `0x08000000`. The image is 1,048,576 bytes and consists of three blocks: the
bootloader (`0x08000000`), the configuration block (`0x08004000`: variable descriptors and product
data) and the application block (`0x08040000`: code, fonts, strings). Code is ARM Thumb-2 (STM32F407).

## 2. Where the base images come from

**The base images are not the work of this project.** They are the output of the open-source
patcher [m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus) (MIT licence, text in
`src/airbreak-plus-LICENSE.txt`), run on a "parent" image that already carried a few hand-made
changes. iVAPS support, the custom-menu framework, the AutoEPAP control code and everything else
described in sections 4 to 6 are airbreak-plus features. This folder only repackages the result as
a byte-exact patch and documents what is in it.

Nothing in this project's records says how the base images were built, so the origin was established
from the images themselves:

{{LINEAGE_TABLE}}

- The two parent images were found in the owner's earlier patch folder; they are not part of this
  folder, but `src/parent_delta.json` holds their differences from the stock image, so they can be
  rebuilt.

{{PARENT_SHA_TABLE}}

- Each base differs from its parent in exactly the same number of bytes, and the two bases differ from
  each other only in the configuration block, where the two parents already differ.
- Re-running the airbreak-plus patcher at commit `8bdccf4d243b5e0219cc18a1ab21c7a244098efe` on each
  parent image, with the option set of section 4 and with the start of the firmware's end-of-image
  code cave moved from `0x080FCF98` to `0x080FCFB8` (the parent keeps 32 bytes of its own code
  there), gives an image that differs from the base **only** in:
  - the bytes inside the two areas that hold injected code (13,967 bytes);
  - 38 bytes outside those areas that encode an address inside them (branch offsets and pointers);
  - the 5-byte build-identity suffix that the patcher appends to the software ID at `0x0804000A`,
    which the base images do not carry.

  No other byte differs, in either model. `src/reproduce.py` repeats this measurement.
- The injected code itself could not be reproduced byte for byte. Built here with GCC 12.2 from the
  same sources, `vid_spoof` is identical, `mop_callback_dispatcher` and `target_rh` are identical
  apart from the fields the patcher fills in, `custom_menu_hooks` has the same length and differs in
  28 bytes (some of them such fields), and `autoepap` is 13,994 bytes against 13,938 in the base images, with the same
  routines in a different encoding. This is what a different compiler version produces. Which
  toolchain built the base images is not established, and neither is the reason for the missing
  software-ID suffix. The dates fit the commit: the base files are dated 2026-11-05, 02:41 and
  02:42 local time, and that commit was the head of the upstream repository when it was fetched at
  02:34 the same day.

## 3. Stage 1: what the parent images already contained

For the ASV model the parent differs from the stock image in 46 bytes:

{{PARENT_BYTES_TABLE}}

plus a 32-byte routine written into erased flash at `0x080FCF98`, four call sites redirected to it,
and the two block checksums. At each of the four sites the routine replaces a call to the firmware function `0x08066F9E` made
with the argument 12. It reads the therapy-mode variable (`0x20D`) with
`variable_get_by_id` (`0x08066FC6`) and returns 1 for mode values below 3 and for 11, and 6 for
every other mode. According to the owner's notes on that earlier work, this selects the therapy
screen style per mode (dial for the CPAP and AutoSet modes, bar with data for the others); this
document did not test it.

{{PARENT_LISTING}}

For the ForHer model the parent carries the same changes and, in addition, the product
configuration of the AirSense 10 AutoSet For Her in the configuration block (the feature
`parent:for-her-product-configuration` in section 4: data between `0x08004008` and `0x0800B520`,
not analysed here). Applying this patch with `--model ForHer` therefore
turns the stock image, which is an AirCurve 10 ASV image, into an image with the For Her product
configuration. The application block of the two models is identical before and after.

## 4. Stage 2: the airbreak-plus run

Option set that reproduces the base images (every option not listed keeps the patcher's default):

{{OPTIONS}}

With these, the patcher reports as applied: `patch-font-repack`, `patch-unlock-uilimits`,
`patch-gui-config`, `patch-ivaps-settings`, `patch-asv-ps-range`, `patch-target-rh`, `patch-autoepap`,
`patch-custom-settings`, `patch-fw-vidspoof`, `patch-expand-heap`, and its two finalisation steps. On
these parent images `patch-gui-config` and `patch-ivaps-settings` change no byte (the parents already
have every descriptor activated), so their presence in the option set cannot be confirmed or excluded
from the images. The full log of the re-run is in `src/reproduction/patcher_verbose_ASV.log`;
addresses in that log that lie inside injected code are those of the re-run, not of the base images.

Every differing byte, by feature (descriptions of the options are the upstream ones):

{{FEATURE_TABLE}}

Notes on the individual features, limited to what the patcher log and the images show:

- **Font repack.** The stock application block stores several fonts whose glyph bitmaps are partly
  identical. The patcher stores each distinct bitmap once, rewrites the glyph tables to point at the
  shared copies (the many small regions between `0x08040000` and `0x0804BFFF` and the large ones
  between `0x0804EF2B` and `0x08060D22`) and leaves four ranges of former font storage erased:
  17,628 bytes in all (section 7). The first of them is where the AutoEPAP code is placed.
- **UI limits.** 18 pressure variables get the range 1.0 to 30.0 cmH2O in their descriptors.
- **ASV pressure-support range.** 14 bytes in descriptors and code that constrain the ASV and
  ASVAuto pressure settings.
- **Custom settings.** The stock Reminders menu item (`0x08062754`) and its page slot (`0x08063778`)
  are disabled and their code space reclaimed: `0x08062756`-`0x0806278F` (58 bytes) and
  `0x0806377E`-`0x080639D3` (598 bytes). The second range now holds the registry of custom menu
  items (below) and, at `0x080639B0`, the member table of the settings group that stores them
  (renamed from `RGL` to `CSG`, 16 to 17 members). Variables that the stock firmware used for
  reminders are redefined in the configuration block for the new settings. The capacity of the
  clinical menu list is raised from 70 to 79 items. Five menu-building call sites and one
  settings-recovery call site are redirected into the `custom_menu_hooks` block (section 5).
- **Target RH.** The stock routine at `0x080D2B80`, which returns a constant, is replaced by a jump
  to the `target_rh` block; the log reports a climate-control target of 85 % relative humidity and a menu setting for it
  (variable `0x09A`).
- **VID spoof.** The `vid_spoof` block is registered as a handler of the mode-change callback;
  upstream describes it as setting the device's variant ID from the therapy mode.
- **Heap expansion.** See section 8.
- **Finalisation.** The mode-change callback slot at `0x08075F74` points to the
  `mop_callback_dispatcher` block, which calls the handlers of its table in turn; the variable
  callback table is extended from 30 to 31 entries and moved to the end of the configuration block
  (`0x0803FF80`).

The registry of custom menu items in the base images (8-byte records: section, flags, variable id,
mode mask; the Full iVAPS+AutoEPAP package explains the fields and changes the first record):

{{REGISTRY_TABLE}}

## 5. Injected code blocks and the hooks that reach them

{{BLOCK_TABLE}}

`listing/injected_code.lst` is a disassembly of all six blocks taken from the base image, and
`payload/` holds them as files. The upstream sources are not copied here; they are the files named in
the table, at the commit given in section 2.

Every site of the stock code or data that the patcher redirects into a block. "Kind" is the form of
the redirection: `bl` (call), `b.w` (jump) or a pointer in a table of the stock firmware. Names are
those the patcher prints.

{{HOOK_TABLE}}

Handler table of `mop_callback_dispatcher` (called when the therapy mode changes; the first entry is
the stock callback that the dispatcher replaced, and the last two of the six slots are empty):

{{MOP_TABLE}}

## 6. AutoEPAP: where it is and how it is connected

- **Code and data:** the `autoepap` block, `0x08054238`-`0x080578A9`, inside the first range freed by
  the font repack. The patcher refuses `--patch-autoepap` without `--patch-font-repack` and
  `--patch-expand-heap`.
- **Connection to the therapy engine:** the 25 `autoepap_*` rows and the `start` row of the hook
  table. Ten of them replace pointers in tables of the stock firmware (method tables of therapy
  workers), the others are calls or jumps placed inside stock routines of the iVAPS pressure path.
  The upstream source (`patches/autoepap/integration.c`) states that the code keeps its state in an
  object it links into the therapy manager's worker list, identified by its method table, instead of
  reserving a RAM address.
- **Settings:** three custom menu items, variables `0x237` (the on/off setting; the stock variable
  name it reuses is `RSA`), `0x1F2` and `0x1F3` (lower and upper EPAP limits; `RDF` and `RDM`), all
  with mode bit `0x200` in the registry (the two limits also carry bit 31), plus a handler in the mode-change table that manages their
  visibility.
- **Not connected:** the patcher's link between AutoEPAP and its Fall Time feature is skipped,
  because Fall Time is not enabled.

How the algorithm works, what pressures it produces and whether it is correct were not examined.
None of the three packages in this folder modifies a byte of the `autoepap` block or of its hook
sites after this patch.

## 7. Flash allocation map

Requirement for all three packages: injected code of one package must never occupy flash used by
another, so that all of it coexists in the final image. The tables below are computed from the
images; `tools/base_allocation.json` holds the same information in machine-readable form.

End of the application block (`0x080FCF00` to the end of the image):

{{TAIL_TABLE}}

Font storage freed by the repack:

{{CAVE_TABLE}}

In addition the base uses, inside areas that hold data in the stock image, the reclaimed Reminders
page (`0x0806377E`-`0x080639D3`, registry and group table) and the end of the configuration block
(`0x0803FF80`-`0x0803FFFD`, variable-callback table).

What follows from this:

- **No overlap.** No range written by the Full iVAPS+AutoEPAP or Learn Targets package touches a
  range the base uses; all of them were erased in the base image. The patch tool enforces this:
  each package records the bytes it expects to find, erased flash included, and refuses to apply if
  any of them differs.
- **The erased gaps at the end of the image are not free for the airbreak-plus build.** (This item
  is inferred from the upstream build rules and the positions of the blocks, not from the image
  alone.) The upstream build assigns a slot to every payload of the firmware version, in a fixed
  order, whether or not the payload is enabled when the image is patched. The gaps between the
  blocks of the first table are the slots of payloads that were not enabled: between
  `mop_callback_dispatcher` and `vid_spoof` the variable-callback dispatcher, the button hooks and
  keep-backlight; between `vid_spoof` and `custom_menu_hooks` the graph, square wave, ASV task
  wrapper, common code, backlight, custom VAuto and LCD payloads; between `custom_menu_hooks` and
  `target_rh` the UART stream schema and language fonts; after `target_rh` the header clock and
  Fall Time. A base rebuilt with any of those options enabled has code in those gaps.
- **The later packages stay out of that area.** Their code is in the freed font storage of the
  second table: at the end of the first range, after `autoepap`, and in the three smaller ranges.
  The build's allocator prefers the end of the image and takes freed font storage only for a
  payload that does not fit there, which with the payloads of this commit means ST iBR (at
  `0x08054118`) and `autoepap`; no payload slot covers the ranges of the later packages.
  `..\airbreak-plus_code_caves_0401.diff` removes those ranges from the patcher's list of usable
  flash. Applied to the commit above it leaves the patcher's layout unchanged, and it makes a later
  build stop with an error instead of allocating them.
- **Remaining free flash** after all three packages: see `free_after_base` in
  `tools/base_allocation.json` minus the ranges in the last column of the two tables.

## 8. RAM

- None of the five airbreak-plus blocks contains writable data: built from the same sources, each
  consists of code and read-only data only, so no fixed RAM address is reserved by them. The parent's
  32-byte routine uses no memory besides the stack.
- `patch-expand-heap` moves the firmware's registry of static destructors from external RAM to the
  processor's core-coupled memory and gives the vacated space to the heap:

{{HEAP_TABLE}}

  The heap grows from 200,000 to 213,848 bytes. The registry now occupies `0x1000E4AC`-`0x1000FFCF`.
  The custom menu items, the AutoEPAP state object and the pages added by the later packages are all
  allocated from this heap; how much of it is in use at run time was not measured.

## 9. Using the patch

Requirements: Python 3, standard library only.

```
python apply_patch.py --list                                       list the regions and the expected SHA-1s
python apply_patch.py --check <image.bin>                          say what an image is
python apply_patch.py --model ASV    <stock.bin> <base_asv.bin>    apply, ASV base
python apply_patch.py --model ForHer <stock.bin> <base_fh.bin>     apply, ForHer base
python apply_patch.py --revert <base.bin> <stock.bin>              undo (the model is recognised)
```

The tool is strict: the input must have the known SHA-1, every region must hold exactly the
expected original bytes, and the result must have the expected SHA-1; otherwise nothing is written.
It never writes over its input. `--model` exists because both models share one input file; the same
`apply_patch.py` is used by the other two packages, where it is not needed.

Block checksums (CRC-16/CCITT-FALSE, polynomial `0x1021`, initial value `0xFFFF`, stored big-endian
in the last two bytes of each block; the tool recomputes them):

{{CRC_TABLE}}

Folder contents:

| Path | What it is |
|---|---|
| `apply_patch.py`, `patch.json` | the patch tool and its data |
| `payload/*.bin` | the six injected code blocks |
| `data/*.bin` | new contents of the nine largest data regions (repacked fonts, registry page) |
| `listing/regions.tsv` | every region: address, length, feature, id |
| `listing/injected_code.lst` | disassembly of the injected blocks |
| `src/reproduce.py` | repeats the origin measurement of section 2 from an airbreak-plus checkout |
| `src/build_payloads_0401.py` | builds the upstream payloads for this firmware version without GNU make |
| `src/attribute.py` | runs the upstream patcher and records which option wrote which bytes |
| `src/upstream_options.txt`, `src/s10_code_caves_0401.diff` | the option set and the one-line cave change used |
| `src/parent_delta.json` | differences of the two parent images from the stock image |
| `src/reproduction/patcher_verbose_ASV.log` | patcher log of the re-run |
| `src/airbreak-plus-LICENSE.txt` | licence of the upstream project |
| `tools/` | `make_annotations.py`, `make_patch.py`, `sources.json`, `annotations.json` (how `patch.json` was produced; the two JSON files contain absolute paths of the build machine), `gen_docs.py`, `README.template.md`, `verify_docs.py`, `feature_summary.json`, `base_allocation.json` |

To repeat the origin measurement: obtain airbreak-plus at the commit of section 2, apply
`src/s10_code_caves_0401.diff`, then

```
python src/reproduce.py <checkout> <stock.bin> ASV <work folder>
```

It needs the Arm GNU toolchain and `awk` on the path. With a compiler other than the one that built
the base images, the first line of its report is not zero; the last line must be.

## 10. What was verified, and what was not

Verified:

- `apply_patch.py` turns the stock image into each base image exactly (SHA-1 above) and `--revert`
  restores the stock image. From there the other two packages produce the menu images and the Learn
  Targets images with their published SHA-1s, for both models.
- Every differing byte is assigned to a feature: to an airbreak-plus option by the instrumented
  re-run, to an injected block by its position, or to the parent image. No byte is left unassigned.
- The tables and listings of this document are checked against the images by `tools/verify_docs.py`.

Not verified or not established:

- The base images were not built here; the build environment, the exact command line and the reason
  for the missing software-ID suffix are unknown. The option set of section 4 is the one that
  reproduces the result, which is not proof that it is the one that was typed.
- No behaviour was tested for this document: not AutoEPAP, not the variant-ID handler, not the
  humidity target, not the per-mode therapy screen. The emulator tests reported by the other two
  packages were run on images that contain all of this, and cover menus, navigation and the Learn
  Targets screens only.
- Whether the stock file is an unmodified factory dump. Another dump of the same firmware version
  in the owner's earlier patch folder (`S10-ASV-406-SX567-0401.bin`, SHA-1
  `701051a5b0ed6664290f779663e1006288616399`) differs from it in 171 bytes: 4 in the bootloader
  block, 164 in the configuration block and 3 in the application block. Which of the two is the
  factory content was not determined.
- Nothing was run on a device.
