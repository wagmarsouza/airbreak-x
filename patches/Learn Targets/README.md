# Learn Targets for the AirCurve 10 SX567-0401 iVAPS menu

> **One patch for the whole block.** This patch needs the menu of the *Full iVAPS+AutoEPAP* package and is meant to go
> with it. The folder [`../Full iVAPS+AutoEPAP/with_learn_targets/`](../Full%20iVAPS%2BAutoEPAP/with_learn_targets/README.md)
> holds the two put together as a single patch, from the base image straight to the image with the menu, the block,
> the live preview and Learn Targets; its output is byte for byte the one of the two patches applied in sequence.

This patch adds the **Learn Targets** function to the iVAPS settings menu of the two modified
SX567-0401 firmware images of this project (the *ASV* image and the *AutoSet For Her* image), the way
the function exists on the SX584 firmwares 0202 / 0204 / 0205:

- a **Learn Targets** item directly below **Mask** in the Settings list, shown only in iVAPS mode;
- a **Learn Targets** page with the countdown in `mm:ss` and a **Stop Learning** button;
- a **Targets Learnt** page with **Accept** and **Cancel**, which opens by itself when learning ends
  with a valid result.

The learning engine itself is factory code of the 0401 and is not modified. The patch adds the menu
entry, the two pages, and three things the factory 0401 lacks for the engine to be usable from the
menu (section 3).

> **Safety.** This is firmware for a medical ventilator. `apply_patch.py` only produces a file on disk.
> The result was exercised in an emulator, not on a device and not with a breathing patient
> (section 8 says exactly what was and was not tested). Writing the image to a device, and using that
> device, is the owner's decision and responsibility.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `apply_patch.py` | Applies, reverts or checks the patch. Python 3, standard library only. |
| `patch.json` | The patch: every changed region with its original and new bytes, and the SHA-1 of each input and output image. |
| `payload/lt_pages.bin` | The injected code and data, 1616 bytes, loaded at `0x08057A78`. |
| `payload/lt_pages.sym`, `.lst` | Symbol map and disassembly of the payload. |
| `src/lt_pages.c` | Source of the payload, commented in English. |
| `src/build_payload.py` | Recompiles the source and checks it against `payload/` and `patch.json`. |
| `src/original/` | The project's original source and generator (comments in Portuguese), kept for traceability. `build_v15.py` contains absolute paths of the development machine. |
| `tools/make_patch.py`, `tools/annotations.json` | How `patch.json` was generated from the before/after images (the image paths in `annotations.json` are those of the development machine). |
| `tools/check_readme.py` | Checks the byte strings, disassembly lines and checksums quoted in this file against the four images (paths given on the command line). |
| `screens/` | Emulator screenshots referred to in section 8. |

## 2. Applying the patch

The input of this patch is the output of the **Full iVAPS+AutoEPAP** patch (folder
`..\Full iVAPS+AutoEPAP\`), that is, the two menu images. It does not apply to the earlier base images:
the Learn Targets item is attached to the call that adds the Mask item (`0x08062414`), and in the base
images that call site is occupied by an earlier menu hook (`bl 0x080FF228`), which the first patch
replaces with the factory call this patch expects. The other eleven regions hold the same original
bytes in the base images.

```
python apply_patch.py <menu image> <output file>           apply
python apply_patch.py --revert <Learn Targets image> <out>  undo
python apply_patch.py --check <image>                identify an image
python apply_patch.py --list                         list the regions
```

The tool recognises the image by its SHA-1, checks the original bytes of every region before changing
anything, recomputes the three block checksums, and writes the output only if its SHA-1 is the
expected one. It never writes over its input.

| Image | Input (menu image) SHA-1 | Output (Learn Targets image) SHA-1 |
|---|---|---|
| ASV | `d219d3672f55cd3adb11b3bc166d2a9705339a8f` | `644a5f0333fd639e8288bdcc4399e7d3c86e010b` |
| For Her | `7d1261b40196cbfda373687267a78cfae97406db` | `6e888e6633360b8c2b4aa6f7dbccc58aa3dbd3a5` |

The patch is byte-for-byte the same for both images except for one checksum: 12 regions totalling
1674 bytes. In each image 1637 bytes of the output differ from the input, four of them checksum bytes.

## 3. Background: what the factory 0401 has and what it lacks

All addresses in this document are flash addresses; the image file is mapped at `0x08000000`, so file
offset = address − `0x08000000`. Variables are named by the three-letter names the firmware uses on
its service port, with their numeric id (the airbreak tool `as10_descriptors.py` lists them).

The factory 0401 firmware already contains:

- the **learning manager** (state machine at `0x080D42EC`, object vtable at `0x080F49E8`). Its state is
  the variable `ZLS`: 0 idle, 1 learning, 2 calculating, 3 valid targets waiting for confirmation.
  Learning starts when the command variable `ILE` ("iVAPS LT") becomes 1. In state 3 the manager waits
  for `ZLC` = 1 (read at `0x080D4424`), then stores Target Pt Rate and Target Va, switches therapy on
  (`ROP` := 1) and clears `ILE`;
- the **end-of-learning dialogs**: "Calculating targets", "Complete / Targets learned, press OK to
  continue", "Learn Targets failed" and "Are you sure? / Cancel Learn Targets?" (prompt/acknowledge
  pairs in the table at `0x080D33B8`, prompt-to-dialog table at `0x080D3820`);
- the strings "Learn Targets" (ids 6 and 37), "Accept" (102) and "Cancel" (95).

Comparing with the 0204 firmware, where the function is complete, three things are missing in the 0401
besides the menu entry itself. Each was found by measurement in the emulator:

1. **The system state "learning" is forbidden.** The system-state variable `ZRM` (id `0x20F`) has an
   allowed-values mask of `0xDFF` in the 0401, which excludes value 9, the value the system takes while
   learning. With the mask unchanged the device starts learning but considers itself stopped, and
   neither the Start/Stop key nor the cancel command ends it.
2. **Nothing can confirm a valid result.** In the 0204 the only writer of `ZLC` := 1 is the Accept
   button of a "Targets Learnt" page, which the 0204 opens from its page-synchronisation routine
   (`0x08047424` there: clinical menu open and `ZLS` = 3 → page 17, item 1). The 0401 has neither that
   page nor that rule, so a valid result stays in `ZLS` = 3 forever. The factory "Targets learned"
   dialog only acknowledges the prompt; it does not write `ZLC`.
3. **The "Calculating targets" prompt is never withdrawn.** The 0401 manager requests it when the
   calculation starts (`0x080D4378`, a call to `0x080670DE(0xF, 1)` that sets member 1 of the set
   variable `ZPK`) and has no matching clear. The 0204 manager clears it when it leaves the calculation
   and when it leaves learning. Without the clear, the prompt returns after the result is acknowledged
   and stays on screen with the device stopped.

## 4. What the patched firmware does

**Settings list.** In iVAPS mode the line **Learn Targets >** appears directly below **Mask**. The
item is the factory "button bound to a variable" on `ILE`, so the firmware lists it only when `ILE` is
available, which is the case in iVAPS mode only. In every other mode the list is unchanged.

**Starting.** Selecting the item writes `ILE` := 1 and opens page 15, **Learn Targets**. Its lines, in
order: `< Back` (to Settings), `Learning... mm:ss` (variable `ZIT`), `Calculating... mm:ss` (`ZIC`),
Height (cm or inches), EPAP, PS, `< Stop Learning`, Min PS, Max PS, Ti Max, Ti Min, Trigger, Cycle,
Mask. As everywhere in this menu, a line bound to a variable is listed only while that variable is
visible. While learning runs, the factory "go to the default page" action leads to this page instead of
the therapy screen, which would otherwise cover it.

**Stopping.** `< Stop Learning` writes `ZUI` := 4, the command the 0204 uses on the same button. The
firmware then shows its own dialog "Cancel Learn Targets? No / Yes". *Yes* ends learning and the device
goes to standby; *No* continues.

**End with a valid result.** The factory sequence runs ("Calculating targets", then "Targets learned,
press OK to continue"). After OK, page 16 **Targets Learnt** opens with the cursor on Accept. Its lines:
`Targets Learnt` (text), `Accept >`, Height, Target Pt Rate, Target Va (the learnt values `ZLR`, `ZLV`),
`< Cancel`. *Accept* writes `ZLC` := 1, upon which the engine stores the targets and continues in
therapy, and the screen goes to the model's therapy page. *Cancel* writes `ZUI` := 4, with the same
dialog and outcome as Stop Learning. As in the 0204, the device stays on this page until one of the two
is chosen.

**End with a failed result.** The factory dialog "Learn Targets failed" appears; OK returns the device
to standby with no prompt left on screen.

The texts the 0401 does not have ("Stop Learning", "Targets Learnt") are carried in the payload in the
seven languages of the firmware's language order, copied from strings `0x6E` and 111 of the 0204.

## 5. Changes to the image

Twelve regions change. Eleven are in factory code or data; the twelfth is the payload, written into
flash that is erased (`0xFF`) in the input image (section 10 says why this place was chosen).

| Address | Bytes | Id | Before | After | Purpose |
|---|---|---|---|---|---|
| `0x080085B9` | 1 | `zrm_perm_mask` | `0d` | `0f` | `ZRM` allowed-values mask `0xDFF` → `0xFFF` |
| `0x08062414` | 4 | `hook_mask_item` | `02f03afd` | `f5f770fd` | add Mask, then Learn Targets |
| `0x08063C58` | 4 | `hook_default_page` | `90f82010` | `f4f772f9` | default page is 15 while learning |
| `0x0806E28C` | 4 | `hook_page_create` | `f3f7d2f8` | `e9f7e8fc` | create pages 15 and 16 |
| `0x0806E2F6` | 4 | `hook_page_var` | `f8f766fe` | `e9f78dfc` | open Targets Learnt; withdraw the stale prompt |
| `0x0806E2FC` | 1 | `page_limit` | `0f` | `11` | number of pages 15 → 17 |
| `0x0806E314` | 4 | `hook_item_var` | `f8f757fe` | `e9f799fc` | cursor on Accept |
| `0x0806E342` | 10 | `page_table_direct` | `207804eb80002946c06b` | `e06b227850f822002946` | page lookup through a table pointer |
| `0x0806E362` | 10 | `page_table_zero` | `207804eb80000021c06b` | `e06b227850f822000021` | same |
| `0x0806E378` | 8 | `page_table_get` | `207804eb8000c06b` | `e06b227850f82200` | same |
| `0x0806E382` | 8 | `page_table_activate` | `207804eb8000c06b` | `e06b217850f82100` | same |
| `0x08057A78` | 1616 | `payload` | `ff` × 1616 | `payload/lt_pages.bin` | injected code and data |

In addition the checksums of the two blocks that contain changes are recomputed (section 7).

### 5.1 `0x080085B9` — permit system state 9

The descriptor of `ZRM` (id `0x20F`, entry 2 of the list-variable table) starts at `0x080085AC`; its
32-bit allowed-values mask is at `0x080085B8`. Bit *n* set means value *n* may be stored.

```
before  080085B8  ff 0d 00 00   mask 0x00000DFF   (bit 9 clear)
after   080085B8  ff 0f 00 00   mask 0x00000FFF
```

Only this one byte of data changes; the code that validates and stores the variable is untouched.

### 5.2 `0x08062414` — the Learn Targets item

The site is in the routine that builds the Settings list, at the point where the Mask line (variable
`0x213`) has just been created and is added to the list. The call to the factory "add item to list"
function `0x08064E8C` is redirected to `lt_hook_mask`, which makes that same call first and then adds
the new item. Arguments are unchanged (`r0` = list, `r1` = item).

```
before
08062408  40f21320  movw r0, #0x213
0806240C  03f0a2fc  bl #0x8065d54
08062410  0100      movs r1, r0
08062412  2000      movs r0, r4
08062414  02f03afd  bl #0x8064e8c
after
08062414  f5f770fd  bl #0x8057ef8
```

### 5.3 `0x08063C58` — default page while learning

The factory action "go to the default page" (`0x08063C52`) fetches the menu controller, reads the
default page number from byte `+0x20` of it and stores it in the page variable `0x1BC`. The 4-byte load
is replaced by a call to `lt_default_page_hook`, which performs the same load and returns the result in
`r1`, replaced by 15 only while `ILE` = 1 and the countdown `ZIT` is not zero.

```
before
08063C52  80b5      push {r7, lr}
08063C54  03f0e3fc  bl #0x806761e
08063C58  90f82010  ldrb.w r1, [r0, #0x20]
08063C5C  4ff4de70  mov.w r0, #0x1bc
08063C60  03f00df9  bl #0x8066e7e
after
08063C58  f4f772f9  bl #0x8057f40
```

The default page is read from the controller rather than assumed because it differs between the two
images: the therapy screen is page 9 on the ASV image and page 8 on the For Her image.

### 5.4 `0x0806E28C` — creating the two pages

Inside the menu controller's initialisation, the call to the factory routine that builds all menu
pages (`0x08061434`) is redirected to `lt_create_pages`, which calls that routine and then adds pages
15 and 16 (section 6.2).

```
before
0806E288  2946      mov r1, r5
0806E28A  2046      mov r0, r4
0806E28C  f3f7d2f8  bl #0x8061434
after
0806E28C  e9f7e8fc  bl #0x8057c60
```

### 5.5 `0x0806E2F6`, `0x0806E2FC`, `0x0806E314` — page synchronisation

The routine at `0x0806E2E8` runs on every pass of the user-interface loop (`0x08079DAE`). It reads the
page variable `0x1BC` and the item variable `0x1BD` and switches the displayed page accordingly; a page
number not below the limit is rejected. Both reads are redirected to payload functions with the same
signature as the factory `variable_get` (`0x08066FC6`), and the limit is raised from 15 to 17.

```
before
0806E2F2  4ff4de70  mov.w r0, #0x1bc
0806E2F6  f8f766fe  bl #0x8066fc6
0806E2FA  0746      mov r7, r0
0806E2FC  0f2f      cmp r7, #0xf
0806E2FE  04d3      blo #0x806e30a
after
0806E2F6  e9f78dfc  bl #0x8057c14
0806E2FC  112f      cmp r7, #0x11
```

```
before
0806E310  40f2bd10  movw r0, #0x1bd
0806E314  f8f757fe  bl #0x8066fc6
0806E318  8046      mov r8, r0
after
0806E314  e9f799fc  bl #0x8057c4a
```

### 5.6 `0x0806E342` … `0x0806E382` — page lookup through a table

The factory controller keeps its 15 page pointers inline in the controller object, at offset `+0x3C`,
and the current page number in byte 0. Four short code sequences fetch "the current page object" as
`controller[0x3C + 4 * page]`. To make room for more pages they are changed to fetch
`table[page]`, where `table` is a pointer stored in the first inline slot (`+0x3C`). This is the
extra-pages technique of the airbreak project (`patch-airsense.py`, `custom_patch_menu_hooks`), and
these four replacements are byte-identical to it. `lt_create_pages` builds the table and stores the
pointer.

```
before                                           after
0806E342  2078      ldrb r0, [r4]                0806E342  e06b      ldr r0, [r4, #0x3c]
0806E344  04eb8000  add.w r0, r4, r0, lsl #2     0806E344  2278      ldrb r2, [r4]
0806E348  2946      mov r1, r5                   0806E346  50f82200  ldr.w r0, [r0, r2, lsl #2]
0806E34A  c06b      ldr r0, [r0, #0x3c]          0806E34A  2946      mov r1, r5

0806E362  2078      ldrb r0, [r4]                0806E362  e06b      ldr r0, [r4, #0x3c]
0806E364  04eb8000  add.w r0, r4, r0, lsl #2     0806E364  2278      ldrb r2, [r4]
0806E368  0021      movs r1, #0                  0806E366  50f82200  ldr.w r0, [r0, r2, lsl #2]
0806E36A  c06b      ldr r0, [r0, #0x3c]          0806E36A  0021      movs r1, #0

0806E378  2078      ldrb r0, [r4]                0806E378  e06b      ldr r0, [r4, #0x3c]
0806E37A  04eb8000  add.w r0, r4, r0, lsl #2     0806E37A  2278      ldrb r2, [r4]
0806E37E  c06b      ldr r0, [r0, #0x3c]          0806E37C  50f82200  ldr.w r0, [r0, r2, lsl #2]

0806E382  2078      ldrb r0, [r4]                0806E382  e06b      ldr r0, [r4, #0x3c]
0806E384  04eb8000  add.w r0, r4, r0, lsl #2     0806E384  2178      ldrb r1, [r4]
0806E388  c06b      ldr r0, [r0, #0x3c]          0806E386  50f82100  ldr.w r0, [r0, r1, lsl #2]
```

The fourth sequence uses `r1` as scratch instead of `r2` because it is followed by a tail call that
loads `r1` anyway and must keep `r2`.

## 6. The payload

`payload/lt_pages.bin` is compiled from `src/lt_pages.c` and occupies `0x08057A78`–`0x080580C7`.
That is the end of the first area of font storage that the base's font repack left erased
(`0x080578AC`–`0x080580C7`, 2076 bytes); the 460 bytes before the payload stay erased. It is
position-dependent (linked for this address) and calls factory functions by absolute address.

### 6.1 Layout

| Address | Symbol | Role |
|---|---|---|
| `0x08057A78` | `lt_learnt_pending` | true when `ZUM` ≠ 0 and `ZLS` = 3 |
| `0x08057A94` | `lt_time_text` | value-text method that prints `mm:ss` |
| `0x08057AC0` | `add_time` | adds a countdown line |
| `0x08057AEA` | `add_numeric` | adds a factory numeric line |
| `0x08057B10` | `lt_stop_draw` | draw method of the Stop Learning button |
| `0x08057B74` | `lt_stop_exec` | action: `ZUI` := 4 |
| `0x08057B7E` | `lt_start_exec` | action: `ILE` := 1, page := 15, item := 1 |
| `0x08057BA2` | `add_text` | adds a factory text/float line |
| `0x08057BBE` | `lt_learnt_draw` | draw method of the "Targets Learnt" text line |
| `0x08057BFC` | `lt_accept_exec` | action: `ZLC` := 1, then the factory default-page action |
| `0x08057C14` | `lt_page_var_hook` | **entry** from `0x0806E2F6` |
| `0x08057C4A` | `lt_item_var_hook` | **entry** from `0x0806E314` |
| `0x08057C60` | `lt_create_pages` | **entry** from `0x0806E28C`; the two page builders are inlined here |
| `0x08057EF8` | `lt_hook_mask` | **entry** from `0x08062414` |
| `0x08057F40` | `lt_default_page_hook` | **entry** from `0x08063C58` |
| `0x08057F64`–`0x0805805F` | (data) | the `%02d:%02d` format string and the 14 text strings |
| `0x08058060` | `lt_stop_text` | 7 pointers, "Stop Learning" per language |
| `0x0805807C` | `lt_learnt_text` | 7 pointers, "Targets Learnt" per language |
| `0x08058098` | `lt_stop_vtable` | action vtable (execute = slot 2) |
| `0x080580A8` | `lt_accept_vtable` | action vtable |
| `0x080580B8` | `lt_start_vtable` | action vtable |

### 6.2 The five entry points

**`lt_hook_mask(list, item)`** — makes the displaced call `add_item(list, item)` for Mask, then creates
an action object whose execute method is `lt_start_exec` and adds a factory variable-bound button
(`0x0806568E`) with string 37 "Learn Targets", bound to `ILE` (`0x21A`), carrying that action.

**`lt_create_pages(menu, context)`** — calls the factory page builder, allocates a table of 17
pointers, copies the 15 factory page pointers from `menu + 0x3C` into it, builds page 15 and page 16
into entries 15 and 16, and stores the table pointer at `menu + 0x3C`. From then on the four patched
lookups of section 5.6 read through this table. Both pages are factory scrolling lists (`0x08065358`)
titled with string 6 "Learn Targets", filled with factory item objects:

- numeric lines use the factory numeric item (`0x0806645C`);
- the two countdown lines use the same item with a RAM copy of its 31-entry vtable (`0x080F2BB8`) in
  which entry 25, the method that formats the value text, is `lt_time_text`. The countdown variables
  hold `(minutes << 8) | seconds`; the factory method would print that as `001958`;
- `< Stop Learning` is the factory back-button item (`0x08065604`, vtable `0x080F4094`, 20 entries)
  with a RAM copy of the vtable in which entry 4, the draw method, is `lt_stop_draw`. That function
  repeats the factory draw sequence and prints its own text;
- the `Targets Learnt` line is the factory static-text item (`0x08065FD4`, vtable `0x080F41F4`,
  20 entries) with entry 4 replaced by `lt_learnt_draw`, which calls the factory draw with the empty
  string 0xDE and prints its own text on top;
- `Accept` is a factory back-button item with string 102 and the action `lt_accept_exec`;
- `< Cancel` is a factory back-button item with string 95 and the factory "set variable" action
  (`0x08063BD8`) for `ZUI` := 4.

If any allocation fails the affected line or page is skipped; the factory pages are created first in
all cases.

**`lt_default_page_hook`** (assembly; in: `r0` = menu controller; out: `r1` = page) — loads the factory
default page from `[r0 + 0x20]`; if `ILE` = 1 and `ZIT` ≠ 0 returns 15 instead. Preserves `r4`, `r5`.

**`lt_page_var_hook(var_id)`** — returns the page variable, except that it returns 16 while the
clinical menu is open (`ZUM` ≠ 0) and valid targets wait for confirmation (`ZLS` = 3): the rule the
0204 has in its own page synchronisation. On the way it withdraws the stale prompt: if the status
prompt on screen is "Calculating targets" (`SPM` = 2) and the manager is not calculating (`ZLS` ≠ 2),
it clears member 1 of `ZPK` with the factory function `0x0806710A`, the counterpart of the `0x080670DE`
the manager used to set it.

**`lt_item_var_hook(var_id)`** — returns the item variable, or 1 (the Accept line) under the same
condition.

### 6.3 Firmware functions called

| Address | Name used in the source | What it is |
|---|---|---|
| `0x08061434` | `fw_gui_create_menus` | builds all factory menu pages |
| `0x08063BD8` | `fw_setvar_action` | constructor of the action "variable := value" |
| `0x08063C28` | `fw_page_action` | constructor of the action "go to page, item" |
| `0x08063C52` | `fw_goto_default_page` | the action "go to the default page" |
| `0x08063D5C` | `fw_malloc` | allocator used by the menu code |
| `0x08064E8C` | `fw_add_item` | adds an item to a list |
| `0x08065358` | `fw_scrollbar_init` | constructor of a scrolling list page |
| `0x08065604` | `fw_back_button` | constructor of a button item |
| `0x0806568E` | `fw_var_button` | constructor of a button bound to a variable |
| `0x08065D54` | `fw_text_or_float` | creates the text or numeric line that fits a variable |
| `0x08065FD4` | `fw_static_string` | constructor of a static-text item |
| `0x08066014` | `fw_static_draw` | draw routine of the static-text item |
| `0x0806645C` | `fw_numeric_var` | constructor of a numeric line |
| `0x08066E7E` | `fw_variable_set` | write a variable by id |
| `0x08066FC6` | `fw_variable_get` | read a variable by id |
| `0x0806710A` | `fw_setvar_bit_clear` | clear one member of a set variable |
| `0x0806852C` | `fw_memcpy` | memory copy |
| `0x0806A214`, `0x0806A21C`, `0x0806A220`, `0x0806A23A` | `fw_gui_set_color`, `_set_text_mode`, `_set_text_align`, `_disp_string_at` | graphics library calls |
| `0x0806B242`, `0x0806B286` | `fw_gui_font_default`, `fw_style_for_state` | item font and colours |
| `0x0806D160` | `fw_language` | index of the current language |
| `0x0806D47C`, `0x0806D55E`, `0x0806E3C8` | `fw_item_height`, `fw_item_draw_bg`, `fw_item_draw_icon` | item drawing helpers |
| `0x0806D498` | `fw_snprintf` | formatted print |

### 6.4 Variables used

| Name | Id | Meaning | Access by the payload |
|---|---|---|---|
| (page) | `0x1BC` | current menu page | read, write |
| (item) | `0x1BD` | current menu item | read, write |
| `ILE` | `0x21A` | Learn Targets command, 1 = learn | write 1, read |
| `ZLS` | `0x27B` | learning state 0 / 1 / 2 / 3 | read |
| `ZLC` | `0x27C` | confirmation of the learnt targets | write 1 |
| `ZUI` | `0x2A1` | user-interface command; 4 = cancel Learn Targets | write 4 |
| `ZUM` | `0x2AB` | non-zero while the clinical menu is open | read |
| `SPM` | `0x2A8` | status prompt on screen; 2 = "Calculating targets" | read |
| `ZPK` | set variable, table-6 index `0x0F` | status-prompt requests; member 1 = Calculating | clear member 1 |
| `ZIT`, `ZIC` | `0x1F8`, `0x1F7` | Learning / Calculating countdown | read, displayed |
| `ZLR`, `ZLV` | `0x148`, `0x149` | learnt Target Pt Rate / Target Va | displayed |
| Height cm / in, EPAP, learning PS, Min PS, Max PS, Ti Max, Ti Min, Trigger, Cycle, Mask | `0x02F`, `0x030`, `0x1E9`, `0x1F0`, `0x1EA`, `0x1EB`, `0x1DD`, `0x1DC`, `0x246`, `0x245`, `0x213` | settings | displayed with the factory items |

The payload never writes a therapy setting or a target. Storing the targets and changing the therapy
state is done by the factory manager in response to `ILE`, `ZLC` and `ZUI`.

## 7. Checksums

The image is three blocks, each ending in a big-endian CRC-16/CCITT-FALSE (polynomial `0x1021`, initial
value `0xFFFF`) of the rest of the block: `0x08000000`–`0x08003FFF`, `0x08004000`–`0x0803FFFF` and
`0x08040000`–`0x080FFFFF`, with the checksum in the last two bytes of each. This patch changes the
second block (the `ZRM` byte) and the third (everything else).

| Image | `0x0803FFFE` before → after | `0x080FFFFE` before → after |
|---|---|---|
| ASV | `8eca` → `9631` | `c27b` → `bdc1` |
| For Her | `bfaf` → `a754` | `c27b` → `bdc1` |

The third block is identical in the two images, before and after. The first block (checksum `4fc7`
at `0x08003FFE`) is not touched. `apply_patch.py` computes the checksums itself; the output SHA-1
check confirms them.

## 8. Testing

All tests were run in an emulator of the device (STM32F4 core, display and keys), without a window,
by scripted key and dial input, capturing screenshots and the variable memory. One second of device
time costs about 168 million emulated instructions, so the factory learning time of 20 minutes cannot
be run to its end on the real output files. For the end-of-learning paths, bench copies of the same
patched images were made with the learning time shortened to 20 or 60 seconds, and some of them with
the validity check forced to "valid" (the emulator has no breathing, so real learning always ends as
failed). The bench copies exist only for these tests and are not part of this patch.

The tests below were run on the previous build of this patch: the same source, with the payload
linked for the end-of-image area (`0x080FD530`) instead of its present address; output images
`b46cc8bf2a4248c0deda724f6b2a66b94587687e` (ASV) and `593e1a141bd6a01eaf52887844a2a10e74a232a6`
(For Her). The present build was then compared with it (end of this section).

Final run: 17 emulator executions, all completed, with **no CPU fault** in any of them.

On the two output images of that build:

- the item appears below Mask and opens the Learn Targets page; the countdown runs `19:59` → `19:56`;
  the Stop Learning line is present; system state `ZRM` = 9, `ZLS` = 1, `ILE` = 1
  (`screens/asv_item_and_learn_targets_page.png`, `screens/forher_item_and_learn_targets_page.png`);
- the Settings list walked line by line (40 screenshots per run: ASV image in iVAPS mode, For Her
  image in iVAPS mode, ASV image in ASV mode) is identical to an earlier run of this patch that had
  been compared with the menu image, the new line being the only difference in iVAPS mode;
- ordinary therapy, started and stopped with the key, shows the factory screens: page 9 then standby
  page 7 on the ASV image, page 8 then page 7 on the For Her image.

On the bench copies:

- valid result → "Calculating targets" → "Targets learned" → OK → Targets Learnt page, no prompt left
  → Accept → therapy running (`ROP` = 1, `ZRM` = 4, `ZLC` = 1), therapy page 9 on ASV and 8 on For Her
  (`screens/bench_asv_valid_result_accept.png`, `screens/bench_forher_valid_result_accept.png`);
- valid result → Cancel → "Cancel Learn Targets?" → Yes → standby, both images
  (`screens/bench_asv_valid_result_cancel.png`);
- failed result → "Learn Targets failed" → OK → standby, prompt cleared
  (`screens/bench_asv_failed_result_ok.png`);
- Stop Learning → Yes → standby, on both images; then the Start key starts ordinary therapy; then the
  item starts learning again (`screens/bench_asv_stop_yes_then_learn_again.png`);
- Stop Learning → No → learning continues.

**On a device.** The owner ran Learn Targets on a device with the previous build and reported
(2026-11-13) that it performed the reading, calculated the targets and showed them in the correct
fields. This is the owner's report; it is not a measurement of this document, and it was made with
the previous build, not with the relocated images.

**Previous build against present build.** The 17 runs above were repeated on the
present images (the bench copies rebuilt from them), together with two further runs per model that
edit Target Va (live preview, confirm, cancel with Home, a dial sweep over the block), and compared
with the previous build: 19 pairs of runs, 601 screen captures, every one identical; the therapy and
learning state variables are equal at the end of every pair; all runs completed with no CPU fault.
The package that reproduces the previous build is kept in `..\_previous_build_v14_v15\`.

**Not tested, or not observable in the emulator:**

- a real valid result in the emulator. With the validity check forced and no breathing, the learnt
  targets display as `--` and the stored Target Pt Rate / Target Va equal their defaults;
- the full 20 minutes on the output images (only the start was observed there);
- the texts carried by the payload in languages other than English;
- behaviour after a power cycle during learning;
- how much of the menu heap remains after the additional allocations (both images boot and ran every
  test, but the margin was not measured);
- the relocated images on real hardware.

## 9. Differences from the 0202 / 0204 screens

- The first line of the Learn Targets page is `< Back` (to Settings); the 0204 shows `< Home`.
- The 0204 page continues with the Rise Time block and the Comfort and Accessories sections; this page
  ends at Mask.
- The 0204 goes straight to the Targets Learnt page; here the factory dialog "Targets learned, press OK
  to continue" comes first, because it is part of the 0401's own sequence.
- The Targets Learnt page is a scrolling list with a scroll bar; the 0204 page is a plain list.

## 10. Coexistence with the other packages

Injected code of the three packages of this folder (the base, the Full iVAPS+AutoEPAP patch, this
patch) must never share flash, and must stay clear of the flash that the airbreak-plus build, which
produces the base, can assign to its own payloads. `..\check_coexistence.py` rebuilds the whole
chain from the stock image and checks the first part for all three; its report is
`..\COEXISTENCE.md`. For this patch:

- **Flash.** The payload is written into `0x08057A78`–`0x080580C7`, which is erased in the input
  image; the patch tool refuses to apply if any of those bytes is not `0xFF`. No byte of the payload
  is shared with another package.
- **Why there.** This is the end of the first area of font storage freed by the base's font repack.
  The airbreak-plus build fills the area at the end of the image first, where it keeps a slot for
  each of its payloads, enabled or not, and puts into freed font storage only the two payloads that
  do not fit there (ST iBR and AutoEPAP, at the start of this same area). The AutoEPAP block of the
  base ends at `0x080578AB`; the payload sits at the far end of the area, so that 460 bytes stay
  free between the two for a larger AutoEPAP build. `..\airbreak-plus_code_caves_0401.diff` shortens
  the area in the patcher's list of usable flash so that a later airbreak-plus build cannot allocate
  this range; with the payloads of the commit the base was built from, that change leaves the
  patcher's layout exactly as it was. An earlier build of this patch used the end-of-image area
  (`0x080FD530`), inside the slots of optional airbreak-plus payloads; this build does not touch
  that area.
- **One shared site.** `0x08062414`, the call that adds the Mask item, is written by all three
  packages in turn: the base redirects it to its menu framework, the Full iVAPS+AutoEPAP patch
  restores the stock call when it moves the therapy block, and this patch redirects it to
  `lt_hook_mask`. No other site of this patch is touched by another package.
- **RAM.** The payload has no writable data and reserves no RAM address. Everything it creates is
  allocated once, when the menus are built, from the firmware heap through the firmware allocator:
  about 1 KB in explicit allocations (the page table, three method-table copies, the item and action
  objects), plus whatever the factory constructors allocate internally. The base enlarges that heap
  from 200,000 to 213,848 bytes. How much of it is in use was not measured.
- **Settings list capacity.** The Settings list is created with a fixed capacity, and the append
  routine (`0x08064E8C`) reports error `0x26` when an item is added to a full list. The stock
  capacity is 70 (`movs r2, #0x46` at `0x08061FBA`) and the base raises it to 79. By a count of the
  append calls and of the base's registry records, the final image adds 69 factory items, 9 items of
  the base and the Learn Targets item: **79 items in a list of 79.** It fits, with no slot to
  spare; a further item in this list needs the capacity byte raised as well.

## 11. Rebuilding the payload

```
cd src
python build_payload.py
```

This needs the GNU Arm Embedded toolchain (`arm-none-eabi-gcc`; version 12.2 was used) on the path. The
script compiles `lt_pages.c` for load address `0x08057A78` with `-mcpu=cortex-m4 -mthumb -Os
-ffreestanding -nostdlib`, passing the firmware functions as absolute linker symbols, and reports
whether the result is identical to `payload/lt_pages.bin` and whether the five hook instructions
match `patch.json`. A different compiler version may produce different, equally valid code; in that
case the payload and the five hook instructions have to be replaced together and `patch.json`
regenerated with `tools/make_patch.py`.
