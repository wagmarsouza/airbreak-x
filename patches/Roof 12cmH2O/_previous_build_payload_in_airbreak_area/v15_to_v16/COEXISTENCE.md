# Coexistence of the patch packages

Chain: (starting at the base images) Full iVAPS+AutoEPAP -> Learn Targets -> Roof 12cmH2O/v15_to_v16

## ASV

| Stage | SHA-1 |
|---|---|
| input | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| after Full iVAPS+AutoEPAP | `7d6839e1b65b1b545c75714de7659bf5fff7c842` |
| after Learn Targets | `b46cc8bf2a4248c0deda724f6b2a66b94587687e` |
| after Roof 12cmH2O/v15_to_v16 | `6cc9ecbd5ccc2efbfb25390812fdf686da47654d` |

- Injected blocks sharing a byte with another package: **0**
- Injected blocks changed by a later package: **0**
- Injected blocks of the later packages written over non-erased flash: **0**
- Hooks present in the final image that branch into erased flash: **0** (of 18 hooks checked)
- Sites changed by more than one package: **1**

| Address | Bytes | base | Full iVAPS+AutoEPAP | Learn Targets | Roof 12cmH2O/v15_to_v16 | Written by |
|---|---|---|---|---|---|---|
| `0x08062414` | 4 | `9cf008ff` | `02f03afd` | `9bf0ccfa` | `9bf0b4fb` | Full iVAPS+AutoEPAP (`order_therapy_hook_restore`), Learn Targets (`hook_mask_item`), Roof 12cmH2O/v15_to_v16 (`hook_mask_item`) |

### Allocation map of injected blocks (same for both models unless stated)

| Range | Bytes | Package | Block |
|---|---|---|---|
| `0x080FD530`-`0x080FDB7F` | 1616 | Learn Targets | `payload` |
| `0x080FDB80`-`0x080FDBF5` | 118 | Roof 12cmH2O/v15_to_v16 | `payload` |
| `0x080FF5D0`-`0x080FF5D3` | 4 | Full iVAPS+AutoEPAP | `height_section5_stub` |
| `0x080FF664`-`0x080FF673` | 16 | Full iVAPS+AutoEPAP | `group_top_line_gate` |
| `0x080FF6A0`-`0x080FF6C9` | 42 | Full iVAPS+AutoEPAP | `group_bottom_line_gate` |
| `0x080FF6D0`-`0x080FF7D3` | 260 | Full iVAPS+AutoEPAP | `blocksel_stubs` |
| `0x080FF7D4`-`0x080FF90F` | 316 | Full iVAPS+AutoEPAP | `preview_stubs` |
| `0x080FF910`-`0x080FF98D` | 126 | Full iVAPS+AutoEPAP | `preview_copy_mv` |
| `0x080FF992`-`0x080FFA1D` | 140 | Full iVAPS+AutoEPAP | `preview_copy_vt` |
| `0x080FFA20`-`0x080FFB33` | 276 | Full iVAPS+AutoEPAP | `preview_copy_vtkg` |

### Erased flash remaining in the final image (runs of 32 bytes or more, from `0x080FC000`)

| Range | Bytes |
|---|---|
| `0x080FCD18`-`0x080FCF97` | 640 |
| `0x080FCFDC`-`0x080FD497` | 1212 |
| `0x080FDBF6`-`0x080FF227` | 5682 |
| `0x080FF5D4`-`0x080FF663` | 144 |
| `0x080FF674`-`0x080FF69F` | 44 |
| `0x080FFB34`-`0x080FFCC3` | 400 |
| `0x080FFD02`-`0x080FFFFD` | 764 |

### Hooks in the final image and where they lead

| Hook address | Package | Region | Target | Target is in |
|---|---|---|---|---|
| `0x0806207E` | Full iVAPS+AutoEPAP | `height_hook_install` | `0x080FF5D0` | Full iVAPS+AutoEPAP / height_section5_stub |
| `0x080620BE` | Full iVAPS+AutoEPAP | `order_therapy_hook_install` | `0x080FF228` | code already in the input image |
| `0x08062414` | Roof 12cmH2O/v15_to_v16 | `hook_mask_item` | `0x080FDB80` | Roof 12cmH2O/v15_to_v16 / payload |
| `0x0806281A` | Full iVAPS+AutoEPAP | `order_config_hook_install` | `0x080FF238` | code already in the input image |
| `0x080628D2` | Full iVAPS+AutoEPAP | `order_config_hook_restore` | `0x08064E8C` | code already in the input image |
| `0x08063C58` | Learn Targets | `hook_default_page` | `0x080FD9F8` | Learn Targets / payload |
| `0x08064F5A` | Full iVAPS+AutoEPAP | `blocksel_scan_hook` | `0x080FF6D0` | Full iVAPS+AutoEPAP / blocksel_stubs |
| `0x08064F62` | Full iVAPS+AutoEPAP | `blocksel_select_hook` | `0x080FF730` | Full iVAPS+AutoEPAP / blocksel_stubs |
| `0x080651BC` | Full iVAPS+AutoEPAP | `blocksel_bar_hook` | `0x080FF798` | Full iVAPS+AutoEPAP / blocksel_stubs |
| `0x08066490` | Full iVAPS+AutoEPAP | `preview_reload_hook` | `0x080FF7D4` | Full iVAPS+AutoEPAP / preview_stubs |
| `0x080664F8` | Full iVAPS+AutoEPAP | `preview_step_hook` | `0x080FF82C` | Full iVAPS+AutoEPAP / preview_stubs |
| `0x0806D524` | Full iVAPS+AutoEPAP | `preview_state_hook` | `0x080FF842` | Full iVAPS+AutoEPAP / preview_stubs |
| `0x0806D58A` | Full iVAPS+AutoEPAP | `group_top_line_hook` | `0x080FF664` | Full iVAPS+AutoEPAP / group_top_line_gate |
| `0x0806D5A8` | Full iVAPS+AutoEPAP | `group_bottom_line_hook` | `0x080FF6A0` | Full iVAPS+AutoEPAP / group_bottom_line_gate |
| `0x0806E28C` | Learn Targets | `hook_page_create` | `0x080FD718` | Learn Targets / payload |
| `0x0806E2F6` | Learn Targets | `hook_page_var` | `0x080FD6CC` | Learn Targets / payload |
| `0x0806E314` | Learn Targets | `hook_item_var` | `0x080FD702` | Learn Targets / payload |
| `0x080B9A1A` | Roof 12cmH2O/v15_to_v16 | `hook_apnea_ceiling` | `0x080FDBA6` | Roof 12cmH2O/v15_to_v16 / payload |

## ForHer

| Stage | SHA-1 |
|---|---|
| input | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| after Full iVAPS+AutoEPAP | `53d5671ccba5db13b8ccde93d5c93e532790c697` |
| after Learn Targets | `593e1a141bd6a01eaf52887844a2a10e74a232a6` |
| after Roof 12cmH2O/v15_to_v16 | `dd2e70555a2bb284421be192085be41dd703a94b` |

- Injected blocks sharing a byte with another package: **0**
- Injected blocks changed by a later package: **0**
- Injected blocks of the later packages written over non-erased flash: **0**
- Hooks present in the final image that branch into erased flash: **0** (of 18 hooks checked)
- Sites changed by more than one package: **1**

| Address | Bytes | base | Full iVAPS+AutoEPAP | Learn Targets | Roof 12cmH2O/v15_to_v16 | Written by |
|---|---|---|---|---|---|---|
| `0x08062414` | 4 | `9cf008ff` | `02f03afd` | `9bf0ccfa` | `9bf0b4fb` | Full iVAPS+AutoEPAP (`order_therapy_hook_restore`), Learn Targets (`hook_mask_item`), Roof 12cmH2O/v15_to_v16 (`hook_mask_item`) |

## Result

**All checks passed: the packages coexist.**
