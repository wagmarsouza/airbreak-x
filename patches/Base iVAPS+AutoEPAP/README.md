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

| Model | Role | File name | SHA-1 |
|---|---|---|---|
| ASV | input (stock) | `S10-ASV-SX567-0401_All.bin` | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| ASV | output (base) | `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401.bin` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| ForHer | input (stock) | `S10-ASV-SX567-0401_All.bin` | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| ForHer | output (base) | `MOD-S10-Autoset-ForHer-safev2-permode-iVAPS-Id-AutoEPAP-SX567-0401.bin` | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |

Both models start from the same stock file, so the model has to be named when applying
(`--model ASV` or `--model ForHer`, section 9). In each image 51,782 (ASV) or 58,441
(ForHer) bytes differ from the stock image. `patch.json` describes them as 842 regions
totalling 86,132 bytes; the complete list, with the feature each region belongs to, is in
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

| From | To | Differing bytes | of which in the bootloader / configuration / application block |
|---|---|---|---|
| stock | ASV parent | 46 | 0 / 4 / 42 |
| ASV parent | ASV base | 51,740 | 0 / 327 / 51413 |
| stock | ASV base | 51,782 | 0 / 329 / 51453 |
| stock | ForHer parent | 6,711 | 0 / 6669 / 42 |
| ForHer parent | ForHer base | 51,740 | 0 / 327 / 51413 |
| stock | ForHer base | 58,441 | 0 / 6988 / 51453 |
| ASV parent | ForHer parent | 6,667 | 0 / 6667 / 0 |
| ASV base | ForHer base | 6,668 | 0 / 6668 / 0 |

- The two parent images were found in the owner's earlier patch folder; they are not part of this
  folder, but `src/parent_delta.json` holds their differences from the stock image, so they can be
  rebuilt.

| Model | Parent image (not part of this folder) | SHA-1 |
|---|---|---|
| ASV | `MOD-S10-ASV-safev2-permode-ramp-SX567-0401.bin` | `c16d64a75699630afdd9bf0089bea170e3b38fd9` |
| ForHer | `MOD-S10-Autoset-ForHer-safev2-permode-SX567-0401.bin` | `0d95fbf50b39a8edbf2ae7775ff626e2c0e04d92` |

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

| Address | Stock | Base | Meaning |
|---|---|---|---|
| `0x080084A8` | `04` | `06` | therapy-screen style byte of the product configuration |
| `0x0800898C` | `03` | `07` | allowed-values mask of the Ramp Time variable (adds the value Auto) |

plus a 32-byte routine written into erased flash at `0x080FCF98`, four call sites redirected to it,
and the two block checksums. At each of the four sites the routine replaces a call to the firmware function `0x08066F9E` made
with the argument 12. It reads the therapy-mode variable (`0x20D`) with
`variable_get_by_id` (`0x08066FC6`) and returns 1 for mode values below 3 and for 11, and 6 for
every other mode. According to the owner's notes on that earlier work, this selects the therapy
screen style per mode (dial for the CPAP and AutoSet modes, bar with data for the others); this
document did not test it.

The routine (identical in both parent images):

```
; image: base
080FCF98  00b5      push    {lr}
080FCF9A  40f20d20  movw    r0, #0x20d
080FCF9E  46f6c773  movw    r3, #0x6fc7
080FCFA2  c0f60603  movt    r3, #0x806
080FCFA6  9847      blx     r3
080FCFA8  0328      cmp     r0, #3
080FCFAA  03d3      blo     #0x80fcfb4
080FCFAC  0b28      cmp     r0, #0xb
080FCFAE  01d0      beq     #0x80fcfb4
080FCFB0  0620      movs    r0, #6
080FCFB2  00bd      pop     {pc}
080FCFB4  0120      movs    r0, #1
080FCFB6  00bd      pop     {pc}
```

Call site `0x08062C64`, before and after:

```
; image: stock
08062C5E  02f015f9  bl      #0x8064e8c
08062C62  0c20      movs    r0, #0xc
08062C64  04f09bf9  bl      #0x8066f9e
```
```
; image: base
08062C5E  02f015f9  bl      #0x8064e8c
08062C62  0c20      movs    r0, #0xc
08062C64  9af098f9  bl      #0x80fcf98
```

Call site `0x08062ED4`, before and after:

```
; image: stock
08062ECE  01f0ddff  bl      #0x8064e8c
08062ED2  0c20      movs    r0, #0xc
08062ED4  04f063f8  bl      #0x8066f9e
```
```
; image: base
08062ECE  01f0ddff  bl      #0x8064e8c
08062ED2  0c20      movs    r0, #0xc
08062ED4  9af060f8  bl      #0x80fcf98
```

Call site `0x0806317E`, before and after:

```
; image: stock
08063178  01f088fe  bl      #0x8064e8c
0806317C  0c20      movs    r0, #0xc
0806317E  03f00eff  bl      #0x8066f9e
```
```
; image: base
08063178  01f088fe  bl      #0x8064e8c
0806317C  0c20      movs    r0, #0xc
0806317E  99f00bff  bl      #0x80fcf98
```

Call site `0x08063318`, before and after:

```
; image: stock
08063312  01f0bbfd  bl      #0x8064e8c
08063316  0c20      movs    r0, #0xc
08063318  03f041fe  bl      #0x8066f9e
```
```
; image: base
08063312  01f0bbfd  bl      #0x8064e8c
08063316  0c20      movs    r0, #0xc
08063318  99f03efe  bl      #0x80fcf98
```


For the ForHer model the parent carries the same changes and, in addition, the product
configuration of the AirSense 10 AutoSet For Her in the configuration block (the feature
`parent:for-her-product-configuration` in section 4: data between `0x08004008` and `0x0800B520`,
not analysed here). Applying this patch with `--model ForHer` therefore
turns the stock image, which is an AirCurve 10 ASV image, into an image with the For Her product
configuration. The application block of the two models is identical before and after.

## 4. Stage 2: the airbreak-plus run

Option set that reproduces the base images (every option not listed keeps the patcher's default):

```
--patch-autoepap y
--patch-blx-dump n
--patch-extra-modes n
--patch-unlock-options n
--patch-integrity-check n
--patch-bypass-psuid n
--patch-unlock-languages n
--patch-therapy-screen n
--patch-defaults n
--patch-fw-backlight n
--patch-keep-backlight n
--patch-header-clock n
--patch-custom-palette n
--patch-past-date n
--patch-motor-nagscreen n
--patch-uart-stream-schema n
--patch-edf-merge n
```

With these, the patcher reports as applied: `patch-font-repack`, `patch-unlock-uilimits`,
`patch-gui-config`, `patch-ivaps-settings`, `patch-asv-ps-range`, `patch-target-rh`, `patch-autoepap`,
`patch-custom-settings`, `patch-fw-vidspoof`, `patch-expand-heap`, and its two finalisation steps. On
these parent images `patch-gui-config` and `patch-ivaps-settings` change no byte (the parents already
have every descriptor activated), so their presence in the option set cannot be confirmed or excluded
from the images. The full log of the re-run is in `src/reproduction/patcher_verbose_ASV.log`;
addresses in that log that lie inside injected code are those of the re-run, not of the base images.

Every differing byte, by feature (descriptions of the options are the upstream ones):

| Feature | Regions | Bytes in regions | First address | What it is |
|---|---|---|---|---|
| `parent:for-her-product-configuration` | 27 | 8,373 | `0x08004008` | For Her product configuration (ForHer model only) |
| `patch-custom-settings` | 48 | 940 | `0x080044A0` | airbreak-plus option `--patch-custom-settings`: Add persistent controls to the clinical menu |
| `patch-unlock-uilimits` | 13 | 61 | `0x08004FE4` | airbreak-plus option `--patch-unlock-uilimits`: Unlock higher UI limits |
| `patch-asv-ps-range` | 8 | 14 | `0x08008054` | airbreak-plus option `--patch-asv-ps-range`: Unlock ASV/ASVAuto pressure constraints |
| `parent:therapy-screen-style` | 1 | 1 | `0x080084A8` | parent image: therapy-screen style byte |
| `parent:ramp-auto-option` | 1 | 1 | `0x0800898C` | parent image: Ramp Time option mask |
| `parent:for-her-product-configuration+patch-custom-settings` | 3 | 6 | `0x08009BE5` | bytes written by the For Her configuration in one model and by `patch-custom-settings` in the other |
| `patch-variable-callbacks` | 2 | 136 | `0x0803FF80` | patcher finalisation: extended variable-callback table |
| `patch-font-repack` | 701 | 61,327 | `0x080403A1` | airbreak-plus option `--patch-font-repack`: Reclaim flash space by sharing identical font bitmaps |
| `payload:autoepap` | 1 | 13,940 | `0x08054238` | airbreak-plus payload `autoepap` |
| `parent:per-mode-screen-hook-site` | 4 | 12 | `0x08062C64` | parent image: call sites of the per-mode therapy-screen routine |
| `patch-expand-heap` | 2 | 11 | `0x08068E28` | airbreak-plus option `--patch-expand-heap`: Expand runtime heap by about 13.5 KiB on SX567 firmware |
| `patch-mop-callback-dispatcher` | 1 | 3 | `0x08075F74` | patcher finalisation: mode-change callback slot |
| `patch-autoepap` | 24 | 85 | `0x080A0F74` | airbreak-plus option `--patch-autoepap`: Add adaptive EPAP control in iVAPS |
| `patch-target-rh` | 1 | 4 | `0x080D2B80` | airbreak-plus option `--patch-target-rh`: Set target RH (default: 85%, y: 85%, n: disabled); custom settings adds a 70-100% menu control |
| `payload:tss_mode_screen` | 1 | 32 | `0x080FCF98` | parent image: per-mode therapy-screen routine |
| `payload:mop_callback_dispatcher` | 1 | 36 | `0x080FCFB8` | airbreak-plus payload `mop_callback_dispatcher` |
| `payload:vid_spoof` | 1 | 152 | `0x080FD498` | airbreak-plus payload `vid_spoof` |
| `payload:custom_menu_hooks` | 1 | 936 | `0x080FF228` | airbreak-plus payload `custom_menu_hooks` |
| `payload:target_rh` | 1 | 62 | `0x080FFCC4` | airbreak-plus payload `target_rh` |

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

| Record address | Raw bytes | Section | Flags | Variable id | Mode mask |
|---|---|---|---|---|---|
| `0x0806377E` | `0009300000020080` | 0 | `0x09` | `0x030` | `0x80000200` |
| `0x08063786` | `00094c0100020000` | 0 | `0x09` | `0x14C` | `0x00000200` |
| `0x0806378E` | `00094d0100020000` | 0 | `0x09` | `0x14D` | `0x00000200` |
| `0x08063796` | `00094e0100020000` | 0 | `0x09` | `0x14E` | `0x00000200` |
| `0x0806379E` | `04001902ff0f0000` | 4 | `0x00` | `0x219` | `0x00000FFF` |
| `0x080637A6` | `0000370200020000` | 0 | `0x00` | `0x237` | `0x00000200` |
| `0x080637AE` | `0001f20100020080` | 0 | `0x01` | `0x1F2` | `0x80000200` |
| `0x080637B6` | `0001f30100020080` | 0 | `0x01` | `0x1F3` | `0x80000200` |
| `0x080637BE` | `02019a00ff0f0000` | 2 | `0x01` | `0x09A` | `0x00000FFF` |
| `0x080637C6` | `ffffffffffffffff` | end of registry | | | |

## 5. Injected code blocks and the hooks that reach them

| Block | Address range | Bytes | Origin |
|---|---|---|---|
| `autoepap` | `0x08054238`-`0x080578AB` | 13940 | airbreak-plus `patches/autoepap.c` + `patches/autoepap/*.c` |
| `tss_mode_screen` | `0x080FCF98`-`0x080FCFB7` | 32 | parent image (hand-made) |
| `mop_callback_dispatcher` | `0x080FCFB8`-`0x080FCFE3` | 44 | airbreak-plus `patches/mop_callback_dispatcher.S` |
| `vid_spoof` | `0x080FD498`-`0x080FD52F` | 152 | airbreak-plus `patches/vid_spoof.c` |
| `custom_menu_hooks` | `0x080FF228`-`0x080FF5CF` | 936 | airbreak-plus `patches/custom_menu_hooks.c` + `custom_menu_hooks_entry.S` |
| `target_rh` | `0x080FFCC4`-`0x080FFD01` | 62 | airbreak-plus `patches/target_rh.c` |

`listing/injected_code.lst` is a disassembly of all six blocks taken from the base image, and
`payload/` holds them as files. The upstream sources are not copied here; they are the files named in
the table, at the commit given in section 2.

Every site of the stock code or data that the patcher redirects into a block. "Kind" is the form of
the redirection: `bl` (call), `b.w` (jump) or a pointer in a table of the stock firmware. Names are
those the patcher prints.

| Site | Upstream name of the hook | Kind | Stock bytes | Base bytes | Target in the base | Block + offset |
|---|---|---|---|---|---|---|
| `0x08062414` | therapy menu append | bl | `02f03afd` | `9cf008ff` | `0x080FF228` | `custom_menu_hooks` + 0x0 |
| `0x08062672` | comfort menu append | bl | `02f00bfc` | `9cf0dbfd` | `0x080FF22C` | `custom_menu_hooks` + 0x4 |
| `0x080626FE` | accessories menu append | bl | `02f0c5fb` | `9cf097fd` | `0x080FF230` | `custom_menu_hooks` + 0x8 |
| `0x08062750` | options menu append | bl | `02f09cfb` | `9cf070fd` | `0x080FF234` | `custom_menu_hooks` + 0xC |
| `0x080628D2` | configuration menu append | bl | `02f0dbfa` | `9cf0b1fc` | `0x080FF238` | `custom_menu_hooks` + 0x10 |
| `0x08075F74` | MOP callback[11] | pointer | `59680708` | `b9cf0f08` | `0x080FCFB8` | `mop_callback_dispatcher` + 0x0 |
| `0x080A0F74` | start | bl | `03f0fcf9` | `b5f7dbff` | `0x08056F2E` | `autoepap` + 0x2CF6 |
| `0x080A1F30` | autoepap_leak_ref_hook | bl | `fef77bfc` | `b5f74dfc` | `0x080577CE` | `autoepap` + 0x3596 |
| `0x080A22CC` | autoepap_leak_boundary_hook | b.w | `b4ee410a` | `b5f7efb9` | `0x080576AE` | `autoepap` + 0x3476 |
| `0x080A3778` | autoepap_normalization_hook | b.w | `b0ee081a` | `b3f758bf` | `0x0805762C` | `autoepap` + 0x33F4 |
| `0x080A468A` | autoepap_ibr_ref_hook | bl | `fcf7cef8` | `b3f7a3f8` | `0x080577D4` | `autoepap` + 0x359C |
| `0x080A4A62` | autoepap_ibr_ref_hook | bl | `fbf7e2fe` | `b2f7b7fe` | `0x080577D4` | `autoepap` + 0x359C |
| `0x080A4B56` | autoepap_ibr_ref_hook | bl | `fbf768fe` | `b2f73dfe` | `0x080577D4` | `autoepap` + 0x359C |
| `0x080A5D5C` | autoepap_phase_reset_hook | b.w | `0221bee7` | `b1f788bc` | `0x08057670` | `autoepap` + 0x3438 |
| `0x080AA8D8` | autoepap_timing_gate_hook | b.w | `062904d0` | `acf71ebf` | `0x08057718` | `autoepap` + 0x34E0 |
| `0x080AA984` | autoepap_timing_tail_hook | b.w | `9ded010a` | `acf7f4be` | `0x08057770` | `autoepap` + 0x3538 |
| `0x080ABDCE` | autoepap_epap_ref_hook | bl | `f4f72cfd` | `abf70cfd` | `0x080577EA` | `autoepap` + 0x35B2 |
| `0x080ABF78` | autoepap_epap_ref_hook | bl | `f4f757fc` | `abf737fc` | `0x080577EA` | `autoepap` + 0x35B2 |
| `0x080AC092` | autoepap_epap_ref_hook | bl | `f4f7cafb` | `abf7aafb` | `0x080577EA` | `autoepap` + 0x35B2 |
| `0x080AC150` | autoepap_epap_ref_hook | bl | `f4f76bfb` | `abf74bfb` | `0x080577EA` | `autoepap` + 0x35B2 |
| `0x080BF6BC` | autoepap_landmark_ref_hook | bl | `e1f7c0f8` | `98f784f8` | `0x080577C8` | `autoepap` + 0x3590 |
| `0x080BFA34` | autoepap_landmark_ref_hook | bl | `e0f704ff` | `97f7c8fe` | `0x080577C8` | `autoepap` + 0x3590 |
| `0x080CEFA0` | CSG recovery | bl | `cff76af9` | `30f008fb` | `0x080FF5B4` | `custom_menu_hooks` + 0x38C |
| `0x080D2B80` | climate target-RH routine (not named in the log) | b.w | `9fed7f0a` | `2df0a0b8` | `0x080FFCC4` | `target_rh` + 0x0 |
| `0x080F496C` | autoepap_settings_hook | pointer | `15310e08` | `656d0508` | `0x08056D64` | `autoepap` + 0x2B2C |
| `0x080F91F4` | autoepap_ventilation_mode | pointer | `49400a08` | `8b6f0508` | `0x08056F8A` | `autoepap` + 0x2D52 |
| `0x080F91F8` | autoepap_ventilation_stop | pointer | `610b0a08` | `856f0508` | `0x08056F84` | `autoepap` + 0x2D4C |
| `0x080F91FC` | autoepap_ventilation_update | pointer | `c1410a08` | `01700508` | `0x08057000` | `autoepap` + 0x2DC8 |
| `0x080F93F4` | autoepap_transition | pointer | `85720a08` | `85720508` | `0x08057284` | `autoepap` + 0x304C |
| `0x080F9650` | autoepap_phase_mode | pointer | `155b0a08` | `bb710508` | `0x080571BA` | `autoepap` + 0x2F82 |
| `0x080F9658` | autoepap_phase_update | pointer | `2d5c0a08` | `11720508` | `0x08057210` | `autoepap` + 0x2FD8 |
| `0x080F967C` | autoepap_waveform_hook | pointer | `75be0a08` | `bd6e0508` | `0x08056EBC` | `autoepap` + 0x2C84 |
| `0x080F9C38` | autoepap_timing_mode | pointer | `09a50a08` | `3d730508` | `0x0805733C` | `autoepap` + 0x3104 |
| `0x080F9C40` | autoepap_timing_update | pointer | `3da80a08` | `d1730508` | `0x080573D0` | `autoepap` + 0x3198 |

Handler table of `mop_callback_dispatcher` (called when the therapy mode changes; the first entry is
the stock callback that the dispatcher replaced, and the last two of the six slots are empty):

| Table entry | Value | Points into |
|---|---|---|
| `0x080FCFCC` | `0x08076859` | stock code |
| `0x080FCFD0` | `0x08056D7B` | `autoepap` + 0x2B42 |
| `0x080FCFD4` | `0x080FF37D` | `custom_menu_hooks` + 0x154 |
| `0x080FCFD8` | `0x080FD499` | `vid_spoof` + 0x0 |
| `0x080FCFDC` | `0xFFFFFFFF` | (end of list) |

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

| Range | Bytes | Stock image | Base image | Used by a later package |
|---|---|---|---|---|
| `0x080FCF00`-`0x080FCF97` | 152 | erased | erased |  |
| `0x080FCF98`-`0x080FCFB7` | 32 | erased | in use: `tss_mode_screen` |  |
| `0x080FCFB8`-`0x080FCFDB` | 36 | erased | in use: `mop_callback_dispatcher` |  |
| `0x080FCFDC`-`0x080FCFE3` | 8 | erased | erased |  |
| `0x080FCFE4`-`0x080FD497` | 1204 | erased | erased |  |
| `0x080FD498`-`0x080FD52F` | 152 | erased | in use: `vid_spoof` |  |
| `0x080FD530`-`0x080FF227` | 7416 | erased | erased |  |
| `0x080FF228`-`0x080FF5CF` | 936 | erased | in use: `custom_menu_hooks` |  |
| `0x080FF5D0`-`0x080FFCC3` | 1780 | erased | erased |  |
| `0x080FFCC4`-`0x080FFD01` | 62 | erased | in use: `target_rh` |  |
| `0x080FFD02`-`0x080FFFFD` | 764 | erased | erased |  |
| `0x080FFFFE`-`0x080FFFFF` | 2 | in use | in use: application-block checksum |  |

Font storage freed by the repack:

| Font-storage range freed by the repack | Bytes | In the base image | Used by a later package |
|---|---|---|---|
| `0x08054118`-`0x080580C7` | 16304 | `0x08054118`-`0x08054237` erased (288 bytes); `0x08054238`-`0x080578A9` in use: `autoepap`; `0x080578AA`-`0x080580C7` erased (2078 bytes) | `0x08057A78`-`0x080580C7` Learn Targets patch |
| `0x0805F770`-`0x0805FBAB` | 1084 | `0x0805F770`-`0x0805FBAB` erased (1084 bytes) | `0x0805F770`-`0x0805FB53` Full iVAPS+AutoEPAP patch |
| `0x080975A4`-`0x08097623` | 128 | `0x080975A4`-`0x08097623` erased (128 bytes) | `0x080975A4`-`0x08097621` Full iVAPS+AutoEPAP patch |
| `0x080998CC`-`0x0809993B` | 112 | `0x080998CC`-`0x0809993B` erased (112 bytes) | `0x080998CC`-`0x0809990D` Full iVAPS+AutoEPAP patch |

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

| Word at | Meaning | Stock | Base |
|---|---|---|---|
| `0x08072934` | heap start | `0x6800BCA8` | `0x6800BCA8` |
| `0x08072938` | heap end | `0x6803C9E8` | `0x68040000` |
| `0x08068E28` | destructor registry start | `0x6803C9E8` | `0x1000E4AC` |
| `0x08068E2C` | destructor registry end | `0x6803E50C` | `0x1000FFD0` |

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

| Block | Range | Checksum at | Stock | ASV base | ForHer base |
|---|---|---|---|---|---|
| bootloader | `0x08000000`-`0x08003FFF` | `0x08003FFE` | `4fc7` | `4fc7` | `4fc7` |
| configuration | `0x08004000`-`0x0803FFFF` | `0x0803FFFE` | `b237` | `dbb8` | `eadd` |
| application | `0x08040000`-`0x080FFFFF` | `0x080FFFFE` | `7681` | `54fa` | `54fa` |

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
