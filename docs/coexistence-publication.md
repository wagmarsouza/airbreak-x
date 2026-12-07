# Coexistence of the patch packages

Chain: stock -> Base iVAPS+AutoEPAP -> Full iVAPS+AutoEPAP -> Learn Targets

## ASV

| Stage | SHA-1 |
|---|---|
| input | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| after Base iVAPS+AutoEPAP | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| after Full iVAPS+AutoEPAP | `d219d3672f55cd3adb11b3bc166d2a9705339a8f` |
| after Learn Targets | `644a5f0333fd639e8288bdcc4399e7d3c86e010b` |

- Injected blocks sharing a byte with another package: **0**
  (flash that a package itself erases, 4182 bytes of former font storage in the base, is free for a later package)
- Injected blocks changed by a later package: **0**
- Injected blocks of the later packages written over non-erased flash: **0**
- Hooks present in the final image that branch into erased flash: **0** (of 29 hooks checked)
- Sites changed by more than one package: **4**

| Address | Bytes | stock | Base iVAPS+AutoEPAP | Full iVAPS+AutoEPAP | Learn Targets | Written by |
|---|---|---|---|---|---|---|
| `0x08018934` | 9 | `52656d696e64657273` | `4175746f4550415000` | `4175746f2045504150` | `4175746f2045504150` | Base iVAPS+AutoEPAP (`custom_settings_0031`), Full iVAPS+AutoEPAP (`fmt_auto_epap_label`) |
| `0x08062414` | 4 | `02f03afd` | `9cf008ff` | `02f03afd` | `f5f770fd` | Base iVAPS+AutoEPAP (`custom_settings_0036`), Full iVAPS+AutoEPAP (`order_therapy_hook_restore`), Learn Targets (`hook_mask_item`) |
| `0x080628D2` | 4 | `02f0dbfa` | `9cf0b1fc` | `02f0dbfa` | `02f0dbfa` | Base iVAPS+AutoEPAP (`custom_settings_0040`), Full iVAPS+AutoEPAP (`order_config_hook_restore`) |
| `0x0806377E` | 1 | `00` | `00` | `05` | `05` | Base iVAPS+AutoEPAP (`custom_settings_0041`), Full iVAPS+AutoEPAP (`height_registry_section`) |

### Allocation map of injected blocks (same for both models unless stated)

| Range | Bytes | Package | Block |
|---|---|---|---|
| `0x08054238`-`0x080578AB` | 13940 | Base iVAPS+AutoEPAP | `payload_autoepap` |
| `0x08057A78`-`0x080580C7` | 1616 | Learn Targets | `payload` |
| `0x0805F770`-`0x0805F873` | 260 | Full iVAPS+AutoEPAP | `blocksel_stubs` |
| `0x0805F874`-`0x0805F9AF` | 316 | Full iVAPS+AutoEPAP | `preview_stubs` |
| `0x0805F9B2`-`0x0805FA3D` | 140 | Full iVAPS+AutoEPAP | `preview_copy_vt` |
| `0x0805FA40`-`0x0805FB53` | 276 | Full iVAPS+AutoEPAP | `preview_copy_vtkg` |
| `0x080975A4`-`0x08097621` | 126 | Full iVAPS+AutoEPAP | `preview_copy_mv` |
| `0x080998CC`-`0x080998D1` | 6 | Full iVAPS+AutoEPAP | `height_section5_stub` |
| `0x080998D4`-`0x080998E3` | 16 | Full iVAPS+AutoEPAP | `group_top_line_gate` |
| `0x080998E4`-`0x0809990D` | 42 | Full iVAPS+AutoEPAP | `group_bottom_line_gate` |
| `0x080FCF98`-`0x080FCFB7` | 32 | Base iVAPS+AutoEPAP | `payload_tss_mode_screen` |
| `0x080FCFB8`-`0x080FCFDB` | 36 | Base iVAPS+AutoEPAP | `payload_mop_callback_dispatcher` |
| `0x080FD498`-`0x080FD52F` | 152 | Base iVAPS+AutoEPAP | `payload_vid_spoof` |
| `0x080FF228`-`0x080FF5CF` | 936 | Base iVAPS+AutoEPAP | `payload_custom_menu_hooks` |
| `0x080FFCC4`-`0x080FFD01` | 62 | Base iVAPS+AutoEPAP | `payload_target_rh` |

### Erased flash remaining in the final image (runs of 32 bytes or more, from `0x080FC000`)

| Range | Bytes |
|---|---|
| `0x080FCD18`-`0x080FCF97` | 640 |
| `0x080FCFDC`-`0x080FD497` | 1212 |
| `0x080FD530`-`0x080FF227` | 7416 |
| `0x080FF5D0`-`0x080FFCC3` | 1780 |
| `0x080FFD02`-`0x080FFFFD` | 764 |

### Hooks in the final image and where they lead

| Hook address | Package | Region | Target | Target is in |
|---|---|---|---|---|
| `0x0806207E` | Full iVAPS+AutoEPAP | `height_hook_install` | `0x080998CC` | Full iVAPS+AutoEPAP / height_section5_stub |
| `0x080620BE` | Full iVAPS+AutoEPAP | `order_therapy_hook_install` | `0x080FF228` | Base iVAPS+AutoEPAP / payload_custom_menu_hooks |
| `0x08062414` | Learn Targets | `hook_mask_item` | `0x08057EF8` | Learn Targets / payload |
| `0x08062672` | Base iVAPS+AutoEPAP | `custom_settings_0037` | `0x080FF22C` | Base iVAPS+AutoEPAP / payload_custom_menu_hooks |
| `0x080626FE` | Base iVAPS+AutoEPAP | `custom_settings_0038` | `0x080FF230` | Base iVAPS+AutoEPAP / payload_custom_menu_hooks |
| `0x08062750` | Base iVAPS+AutoEPAP | `custom_settings_0039` | `0x080FF234` | Base iVAPS+AutoEPAP / payload_custom_menu_hooks |
| `0x0806281A` | Full iVAPS+AutoEPAP | `order_config_hook_install` | `0x080FF238` | Base iVAPS+AutoEPAP / payload_custom_menu_hooks |
| `0x080628D2` | Full iVAPS+AutoEPAP | `order_config_hook_restore` | `0x08064E8C` | firmware code |
| `0x08063C58` | Learn Targets | `hook_default_page` | `0x08057F40` | Learn Targets / payload |
| `0x08064F5A` | Full iVAPS+AutoEPAP | `blocksel_scan_hook` | `0x0805F770` | Full iVAPS+AutoEPAP / blocksel_stubs |
| `0x08064F62` | Full iVAPS+AutoEPAP | `blocksel_select_hook` | `0x0805F7D0` | Full iVAPS+AutoEPAP / blocksel_stubs |
| `0x080651BC` | Full iVAPS+AutoEPAP | `blocksel_bar_hook` | `0x0805F838` | Full iVAPS+AutoEPAP / blocksel_stubs |
| `0x08066490` | Full iVAPS+AutoEPAP | `preview_reload_hook` | `0x0805F874` | Full iVAPS+AutoEPAP / preview_stubs |
| `0x080664F8` | Full iVAPS+AutoEPAP | `preview_step_hook` | `0x0805F8CC` | Full iVAPS+AutoEPAP / preview_stubs |
| `0x0806D524` | Full iVAPS+AutoEPAP | `preview_state_hook` | `0x0805F8E2` | Full iVAPS+AutoEPAP / preview_stubs |
| `0x0806D58A` | Full iVAPS+AutoEPAP | `group_top_line_hook` | `0x080998D4` | Full iVAPS+AutoEPAP / group_top_line_gate |
| `0x0806D5A8` | Full iVAPS+AutoEPAP | `group_bottom_line_hook` | `0x080998E4` | Full iVAPS+AutoEPAP / group_bottom_line_gate |
| `0x0806E28C` | Learn Targets | `hook_page_create` | `0x08057C60` | Learn Targets / payload |
| `0x0806E2F6` | Learn Targets | `hook_page_var` | `0x08057C14` | Learn Targets / payload |
| `0x0806E314` | Learn Targets | `hook_item_var` | `0x08057C4A` | Learn Targets / payload |
| `0x080A0F74` | Base iVAPS+AutoEPAP | `autoepap_0001` | `0x08056F2E` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080A22CC` | Base iVAPS+AutoEPAP | `autoepap_0003` | `0x080576AE` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080A3778` | Base iVAPS+AutoEPAP | `autoepap_0004` | `0x0805762C` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080A5D5C` | Base iVAPS+AutoEPAP | `autoepap_0008` | `0x08057670` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080AA8D8` | Base iVAPS+AutoEPAP | `autoepap_0009` | `0x08057718` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080AA984` | Base iVAPS+AutoEPAP | `autoepap_0010` | `0x08057770` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080BFA34` | Base iVAPS+AutoEPAP | `autoepap_0016` | `0x080577C8` | Base iVAPS+AutoEPAP / payload_autoepap |
| `0x080CEFA0` | Base iVAPS+AutoEPAP | `custom_settings_0045` | `0x080FF5B4` | Base iVAPS+AutoEPAP / payload_custom_menu_hooks |
| `0x080D2B80` | Base iVAPS+AutoEPAP | `target_rh_0001` | `0x080FFCC4` | Base iVAPS+AutoEPAP / payload_target_rh |

## ForHer

| Stage | SHA-1 |
|---|---|
| input | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| after Base iVAPS+AutoEPAP | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| after Full iVAPS+AutoEPAP | `7d1261b40196cbfda373687267a78cfae97406db` |
| after Learn Targets | `6e888e6633360b8c2b4aa6f7dbccc58aa3dbd3a5` |

- Injected blocks sharing a byte with another package: **0**
  (flash that a package itself erases, 4318 bytes of former font storage in the base, is free for a later package)
- Injected blocks changed by a later package: **0**
- Injected blocks of the later packages written over non-erased flash: **0**
- Hooks present in the final image that branch into erased flash: **0** (of 29 hooks checked)
- Sites changed by more than one package: **4**

| Address | Bytes | stock | Base iVAPS+AutoEPAP | Full iVAPS+AutoEPAP | Learn Targets | Written by |
|---|---|---|---|---|---|---|
| `0x08018934` | 9 | `52656d696e64657273` | `4175746f4550415000` | `4175746f2045504150` | `4175746f2045504150` | Base iVAPS+AutoEPAP (`custom_settings_0031`), Full iVAPS+AutoEPAP (`fmt_auto_epap_label`) |
| `0x08062414` | 4 | `02f03afd` | `9cf008ff` | `02f03afd` | `f5f770fd` | Base iVAPS+AutoEPAP (`custom_settings_0036`), Full iVAPS+AutoEPAP (`order_therapy_hook_restore`), Learn Targets (`hook_mask_item`) |
| `0x080628D2` | 4 | `02f0dbfa` | `9cf0b1fc` | `02f0dbfa` | `02f0dbfa` | Base iVAPS+AutoEPAP (`custom_settings_0040`), Full iVAPS+AutoEPAP (`order_config_hook_restore`) |
| `0x0806377E` | 1 | `00` | `00` | `05` | `05` | Base iVAPS+AutoEPAP (`custom_settings_0041`), Full iVAPS+AutoEPAP (`height_registry_section`) |

## Other packages in this folder

**Roof 12cmH2O** (applies to an image with SHA-1 `60d7846b...`; not part of the chain above):

- injected block `payload_glyph` at `0x0803FEEC`-`0x0803FF15` (42 bytes)
- injected block `payload_code` at `0x0805FB54`-`0x0805FBAB` (88 bytes)
- injected block `payload_label` at `0x0809990E`-`0x08099931` (36 bytes)
- regions overlapping an injected block of the chain: **0**
- sites that later packages of the chain also write: `0x08062414` (`hook_mask_item`; also written by Full iVAPS+AutoEPAP, Learn Targets). This package and those cannot both be applied as they are: each expects the bytes of its own input image there.

## Result

**All checks passed: the packages coexist.**
