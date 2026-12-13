# Full iVAPS menu with Learn Targets: the whole block in one patch (SX567-0401)

> **Safety notice.** This is a modification of the firmware of a medical ventilation device. The tools in this
> folder only read one file and write another; nothing here writes to a device. Everything this patch contains was
> exercised in a firmware emulator only; none of it has been run on hardware.

This folder holds **one patch** that takes a base image straight to the image with the complete iVAPS menu:

- the iVAPS therapy menu in its order, with Height and Height Units in their place;
- **Target Va** and its three read-only values (MV, Vt, Vt/kg) drawn and selected as **one block**;
- the format of three values;
- the **live preview** of those three values while Target Va is being edited;
- **Learn Targets**: the item below Mask, the page with the countdown and Stop Learning, and the Targets Learnt
  page with Accept and Cancel.

It is the patch of this package (*Full iVAPS+AutoEPAP*, the menu) and the patch of the *Learn Targets* package put
together. The output image is, **byte for byte**, the one those two give when applied one after the other; nothing
was changed, added or left out. The two parts belong together: Learn Targets needs the menu of this package, and
this is the way to get both at once.

| Model | Input: the base image | Output |
|---|---|---|
| ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` | `644a5f0333fd639e8288bdcc4399e7d3c86e010b` |
| ForHer | `9b102de94cf89526c13b378a76b1572d61f1d0f7` | `6e888e6633360b8c2b4aa6f7dbccc58aa3dbd3a5` |

```sh
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The model is recognised by the SHA-1 of the input; any other input is refused.

## Where the input comes from, and credit

The base image is not a factory image. From a factory image the path is:

| Step | Model | SHA-1 |
|---|---|---|
| factory SX567-0401 image (not distributed here) | | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* | ASV | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch | ASV | `644a5f0333fd639e8288bdcc4399e7d3c86e010b` |
| + package *Base iVAPS+AutoEPAP* | ForHer | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| + this patch | ForHer | `6e888e6633360b8c2b4aa6f7dbccc58aa3dbd3a5` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the airbreak-plus option set that produces it. iVAPS
support, the custom-menu framework and AutoEPAP are airbreak-plus features; the menu arrangement, the block, the
live preview and the Learn Targets pages are developments of this collection. The learning engine itself is
factory code of the 0401 and is not modified.

## What is in the patch

36 regions, 2920 bytes: 24 from the menu part and 12 from Learn Targets. One site is written
by both parts when they are applied separately, the call that appends the Mask item: the menu part puts the factory
call back there and Learn Targets then hooks it. Here that site is one region, from the base image straight to the
Learn Targets hook.

| Address | Bytes | Region | Kind | Part | What it is |
|---|---|---|---|---|---|
| `0x08008190` | 1 | `fmt_target_pt_rate_decimals` | data | menu | Target Pt Rate descriptor: decimals 1 -> 0 (shows 15 instead of 15.0) |
| `0x080085B9` | 1 | `zrm_perm_mask` | data | Learn Targets | System-state variable ZRM: allowed-values mask 0xDFF -> 0xFFF (permits state 9 = learning) |
| `0x08018934` | 12 | `fmt_auto_epap_label` | data | menu | Label string 'AutoEPAP' -> 'Auto EPAP' (same 12-byte slot) |
| `0x08057A78` | 1616 | `lt_payload` | payload | Learn Targets | Injected code and data (lt_pages.c) in font storage left erased by the base — `payload/lt_pages.bin` |
| `0x0805F770` | 260 | `blocksel_stubs` | payload | menu | Block-selection stubs stub1/stub2/stub3 and helpers (260 bytes) — `payload/block_selection.bin` |
| `0x0805F874` | 316 | `preview_stubs` | payload | menu | Live-preview stubs stub_get/stub_step/stub_state and helpers (316 bytes) — `payload/live_preview.bin` |
| `0x0805F9B2` | 140 | `preview_copy_vt` | payload | menu | Relocated copy of the stock Vt calculation 0x080771FA with Target Va taken from r11 — `payload/copy_vt.bin` |
| `0x0805FA40` | 276 | `preview_copy_vtkg` | payload | menu | Relocated copy of the stock Vt/kg calculation 0x080774A4 with Target Va taken from r11 — `payload/copy_vtkg.bin` |
| `0x0806207E` | 4 | `height_hook_install` | hook | menu | Append of the hidden native Height item: bl scrollbar_add_item -> bl section-5 stub (custom Height lands second) |
| `0x080620AC` | 2 | `fmt_target_va_units` | code | menu | Target Va item constructor flags: movs r2,#0 -> movs r2,#1 (show the unit, 5.2L/min) |
| `0x080620BE` | 4 | `order_therapy_hook_install` | hook | menu | Append of Target Va: bl scrollbar_add_item -> bl therapy section stub (custom therapy block follows Target Va) |
| `0x08062414` | 4 | `hook_mask_item` | hook | Learn Targets | Settings list builder: the call that adds the Mask item now goes to lt_hook_mask (adds Mask, then Learn Targets) (the menu part of this patch, applied alone, puts the factory call back at this site; here the site goes straight from the base image to the Learn Targets hook) |
| `0x0806281A` | 4 | `order_config_hook_install` | hook | menu | Append of Temp. Units: bl scrollbar_add_item -> bl configuration section stub (Height Units follows Temp. Units) |
| `0x080628D2` | 4 | `order_config_hook_restore` | hook | menu | Last Configuration append: bl configuration section stub -> bl scrollbar_add_item (stock call restored) |
| `0x0806377E` | 1 | `height_registry_section` | data | menu | Custom-menu registry entry 0 (Height, var 0x030): section 0 -> 5 |
| `0x08063C58` | 4 | `hook_default_page` | hook | Learn Targets | Factory 'go to default page' action: page number comes from lt_default_page_hook (page 15 while learning) |
| `0x08064F5A` | 4 | `blocksel_scan_hook` | hook | menu | Cursor-move scan: ldr r1,[r1,#0x2c]; blx r1 -> bl stub1 (dial skips MV, Vt, Vt/kg) |
| `0x08064F62` | 4 | `blocksel_select_hook` | hook | menu | Cursor-move selection: ldr r2,[r4]; mov r1,r6 -> b.w stub2 (step-by-step selection, whole block kept on screen) |
| `0x080651BC` | 4 | `blocksel_bar_hook` | hook | menu | Selection bar height: bl item_height -> bl stub3 (bar covers the item plus its derived rows) |
| `0x08066490` | 4 | `preview_reload_hook` | hook | menu | Numeric item reload: bl variable_get_by_id -> bl stub_get (derived rows show the preview while Target Va is edited) |
| `0x080664F8` | 4 | `preview_step_hook` | hook | menu | Numeric item edit step: bl accessor_release -> bl stub_step (derived rows reload after each dial step) |
| `0x0806D524` | 4 | `preview_state_hook` | hook | menu | Item state setter tail: strb r5,[r4,#8]; pop -> b.w stub_state (derived rows reload when editing ends) |
| `0x0806D58A` | 4 | `group_top_line_hook` | hook | menu | Row frame, top border: bl draw_line -> bl top gate (no top line on MV, Vt, Vt/kg) |
| `0x0806D5A8` | 4 | `group_bottom_line_hook` | hook | menu | Row frame, bottom border: subs r2,r5,#1; pop.w (first half) -> bl bottom gate (no bottom line on Target Va, MV, Vt) |
| `0x0806E28C` | 4 | `hook_page_create` | hook | Learn Targets | Menu controller init: the call to gui_create_menus goes to lt_create_pages (factory pages + pages 15 and 16) |
| `0x0806E2F6` | 4 | `hook_page_var` | hook | Learn Targets | Page sync: the read of the page variable goes to lt_page_var_hook (page 16 when valid targets await confirmation) |
| `0x0806E2FC` | 1 | `page_limit` | code | Learn Targets | Page sync: page-count limit 15 -> 17 (immediate of cmp r7, #n) |
| `0x0806E314` | 4 | `hook_item_var` | hook | Learn Targets | Page sync: the read of the item variable goes to lt_item_var_hook (cursor on Accept) |
| `0x0806E342` | 10 | `page_table_direct` | code | Learn Targets | Page lookup (set page): inline page array -> pointer to page table |
| `0x0806E362` | 10 | `page_table_zero` | code | Learn Targets | Page lookup (current page, arg 0): inline page array -> pointer to page table |
| `0x0806E378` | 8 | `page_table_get` | code | Learn Targets | Page lookup (get current page object): inline page array -> pointer to page table |
| `0x0806E382` | 8 | `page_table_activate` | code | Learn Targets | Page lookup (activate current page): inline page array -> pointer to page table |
| `0x080975A4` | 126 | `preview_copy_mv` | payload | menu | Relocated copy of the stock MV calculation 0x080770B4 with Target Va taken from r11 — `payload/copy_mv.bin` |
| `0x080998CC` | 6 | `height_section5_stub` | payload | menu | Section stub 5: movs r2,#5; b custom_menu_hook_common — `payload/height_section5_stub.bin` |
| `0x080998D4` | 16 | `group_top_line_gate` | payload | menu | Top-border gate (16 bytes) — `payload/divider_top_gate.bin` |
| `0x080998E4` | 42 | `group_bottom_line_gate` | payload | menu | Bottom-border gate (42 bytes) — `payload/divider_bottom_gate.bin` |

How each region works, with listings of the injected code, is described in the two documents this patch is made of:
[the menu](../README.md) and [Learn Targets](../../Learn%20Targets/README.md). Their sources are in `../src/` and in
`../../Learn Targets/src/`; the payload files of this folder are the same bytes as theirs.

## What was checked on this patch

- `apply_patch.py` on both models: the output is the declared image, and `--revert` gives back the base image, byte
  for byte.
- The output of this patch equals the output of the two-step path (`../apply_patch.py`, then
  `../../Learn Targets/apply_patch.py`), byte for byte, on both models.
- Nothing else was run again for this folder: what was tested, and what was not, is what the two documents above
  report for the same bytes.

The two separate patches stay in their folders: they are the same change in two steps, and the chain of the other
packages and the coexistence check of this collection are written in terms of them.
