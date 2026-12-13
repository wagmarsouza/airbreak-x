# Res Run Hours (reset of the run-hour meters) for SX567-0401 ASV

## Revision 2026-12-12

Only the variant `from_v23` changed again, because its input changed (the KairosPAP package was revised on
2026-12-12): v23 `a45a982f00099a54f56c83e67814659e9f183fde` -> v23h `7f4367e678a75cef298c406f17bb1fc274dffdd6`
(checksums 5ee5 / fc23). The payload and every region are the same as before; apply and revert were rerun on the
three variants, and `.` and `from_v22/` gave the same output images as before (`a81dea66…`, `08131c45…`).

### Input images, and what this patch needs from airbreak-plus

No variant can be applied to a factory image; `apply_patch.py` refuses any input whose SHA-1 is not the expected
one. From a factory image the shortest path is:

| Step | SHA-1 |
|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | `a81dea66d0d0472fa342f9127f45f3de1e0b1cc5` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the option set that produces it. This patch was built and
checked on that base and on the images that follow it in this collection; a factory image patched with a smaller
airbreak-plus option set was not tried. The regions this patch shares with the base are listed by
`tools/check_stack.py`.

## Revision 2026-11-22

Only the variant `from_v23` changed, because its input changed (the KairosPAP package was revised): v23
`eefebdda0e549adcedc3691aad44a44a00af5623` -> v23h `2542f7dc082622f06edd74123699c535d47332a8` (checksums 83c7 / dddd).
The payload and every region are the same as before; apply and revert were rerun on the three variants.


This patch adds one item, **Res Run Hours** (reset of the run hours), to the **Settings** list of
the clinical menu, in every therapy mode, right above **Restore Defaults**. Like Restore Defaults
it is drawn with a **>** and asks for confirmation before it acts: it opens a page titled
"Res Run Hours" with **Cancel**, **No** and **Yes**.

- **Yes**: the three run-hour meters of the machine are set to 0. They are the firmware variables
  MHR, MHS and MHU, whose values are kept in RAM at `0x20009C74`, `0x20009C7C` and `0x20009C84`.
  Then the firmware's own **Complete** window appears, the one the factory shows after Erase Data,
  with the text "Run Hours Reseted" and an **OK** button; OK closes it.
- **No** or **Cancel**: nothing is written and no window appears.

The meters are zeroed with the firmware's own routine for setting a variable, so everything the
firmware does when one of these variables changes (locking, notification, storage) happens as for
any other write. The firmware keeps counting from 0 afterwards.

The name is translated, abbreviated, into the seven languages of the image; the page uses the
factory words for Cancel, No and Yes of each language. The text of the Complete window is
translated too; its title and its OK button are the factory strings of each language. The English
text is the wording asked for by the owner of this project. The item was first called "Res Hour
Counter"; the folder and the file names of this package keep that name.

The patch writes nothing inside the area that airbreak-plus reserves for its own payloads
(`0x080FCF98`–`0x080FFFFE`), nor in the flash that the other packages of this folder use.

Nothing here writes to a device. The tools only produce files.

There are three variants of the same patch, for three input images (ASV line only):

| Folder | Input → output | SHA-1 in → out |
|---|---|---|
| `.` | base → base + Res Run Hours (`…-0401-ResHourCounter.bin`) | `60d7846b…` → `a81dea66d0d0472fa342f9127f45f3de1e0b1cc5` |
| `from_v22/` | v22 → **v22h** (`…_v22h_…_RampAuto_AutoLight.bin`) | `015b8e5a…` → `08131c45dc44e6ab4eb1b7a4f9b6507855ca8578` |
| `from_v23/` | v23 → **v23h** (`…_v23h_…_AutoLight_KPAP.bin`) | `a45a982f…` → `7f4367e678a75cef298c406f17bb1fc274dffdd6` |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. The v22 image is the output
of the *Auto Light* package (`from_v21/`), the v23 image the output of the *KairosPAP* package
(`from_v22/`). This file describes the base variant; section 11 lists what differs in the others.

The first build of this package (2026-11-15: outputs `b15194da…`, `b526ef9b…`, `c83d5d6e…`) had no
Complete window. The images of that build are superseded by the ones above.

Position in the list. In v22h and v23h the end of the list is Temp. Units, Height Units,
**Res Run Hours**, Restore Defaults, Erase Data, About. In the base image Height Units is not
above Restore Defaults but at the very end of the list, below About, so there the end of the list
is Temp. Units, **Res Run Hours**, Restore Defaults, Erase Data, About, Height Units.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch: 10 regions (676 bytes) with the bytes before and after |
| `apply_patch.py` | Applies, reverts or checks the patch (Python 3 standard library only) |
| `payload/reshour_code.bin` | 248 bytes of code injected at `0x0803FB00` |
| `payload/reshour.lst`, `payload/reshour.sym` | Disassembly and symbol map of the payload |
| `src/reshour.c` | Source of the payload |
| `src/build_payload.py` | Rebuilds the payload and checks it against each `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/check_readme.py` | Checks the addresses and bytes quoted in this file against the images |
| `tools/unit_test_reshour.py` | Runs the injected routines of an image in Unicorn (section 8.1) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `screens/` | Emulator screenshots referred to in section 8.2 |
| `from_v22/`, `from_v23/` | The other variants: `patch.json`, `apply_patch.py`, `payload/` (section 11) |

## 2. Applying the patch

```
python apply_patch.py <base image> <output image>
python apply_patch.py --revert <patched image> <output image>
python apply_patch.py --check <image>
python apply_patch.py --list
```

The tool recognises the input by its SHA-1, checks that every patched site holds the expected
bytes, writes the new bytes, recomputes the block checksums and checks the SHA-1 of the result. If
anything does not match, nothing is written. For the v22 image use the `apply_patch.py` inside
`from_v22/`, for the v23 image the one inside `from_v23/`.

## 3. Background

### 3.1 The three run-hour meters

The firmware has three numeric variables that count running time. Their descriptors are in the
table of numeric variables (28-byte records from `0x08004EF4`):

| Variable | Id | Table index | Descriptor | Name string | Value in RAM |
|---|---|---|---|---|---|
| MHR | `0x00DB` | `0xBD` | `0x080063A0` | 84 "Run Hrs", unit "hrs" | `0x20009C74` |
| MHS | `0x00DC` | `0xBE` | `0x080063BC` | none | `0x20009C7C` |
| MHU | `0x00DD` | `0xBF` | `0x080063D8` | 84 "Run Hrs", no unit | `0x20009C84` |

All three count **seconds** (minimum 0, maximum 2147482800, shown divided by 3600, that is up to
596523 hours). Every numeric variable has an 8-byte state in RAM at `0x20009688 + 8 × index`,
with the value in the second word; that gives the three addresses above. Together with HOU they
are members of the variable group PDL (34 variables). According to the reference notes of this
project the firmware keeps these four in the header of its EEPROM and rewrites it by itself; that
was not exercised here (section 8.4).

They are counted by one routine, `0x080C3D28`. Its beginning, for MHR:

```
080C3D28  00 b5        push    {lr}
080C3D2A  ab b0        sub     sp, #0xac
080C3D2C  bf f7 d6 fc  bl      #0x80836dc          object that knows whether the machine is running
080C3D30  01 68        ldr     r1, [r0]
080C3D32  c9 6a        ldr     r1, [r1, #0x2c]
080C3D34  88 47        blx     r1
080C3D36  01 28        cmp     r0, #1
080C3D38  3b d1        bne     #0x80c3db2          not 1: nothing is counted
080C3D3A  00 f0 46 f8  bl      #0x80c3dca          open variable index 0xBD (MHR)
080C3D3E  a8 f7 e4 fd  bl      #0x806c90a          lock
080C3D42  1c a8        add     r0, sp, #0x70
080C3D44  a8 f7 84 ff  bl      #0x806cc50          read
080C3D48  41 1c        adds    r1, r0, #1
080C3D4A  1c a8        add     r0, sp, #0x70
080C3D4C  a8 f7 85 ff  bl      #0x806cc5a          write value + 1
080C3D50  01 23        movs    r3, #1
080C3D52  01 22        movs    r2, #1
080C3D54  00 21        movs    r1, #0
080C3D56  1c a8        add     r0, sp, #0x70
080C3D58  a7 f7 6f f8  bl      #0x806ae3a          notify
```

The same follows for index `0xBE` (MHS) and `0xBF` (MHU). The three helpers that open the
variables:

```
080C3DB6  00 22        movs    r2, #0
080C3DB8  bf 21        movs    r1, #0xbf
080C3DBA  00 a8        add     r0, sp, #0
080C3DBC  a8 f7 b5 bc  b.w     #0x806c72a
080C3DC0  00 22        movs    r2, #0
080C3DC2  be 21        movs    r1, #0xbe
080C3DC4  0e a8        add     r0, sp, #0x38
080C3DC6  a8 f7 b0 bc  b.w     #0x806c72a
080C3DCA  00 22        movs    r2, #0
080C3DCC  bd 21        movs    r1, #0xbd
080C3DCE  1c a8        add     r0, sp, #0x70
080C3DD0  a8 f7 ab bc  b.w     #0x806c72a
```

The routine reads each variable, adds 1 and writes it back. There is no separate accumulator: the
variable is the counter. A value written by anybody else is therefore simply the value the next
count starts from.

The condition at `0x080C3D36` was not decoded further; from the names of the variables it is taken
to be "the blower is running". How often the routine is called was not measured (the unit of
seconds suggests once per second).

There is a fourth hour counter, HOU (variable `0x013B`, index `0x11D`, "Used Hrs", value at
`0x20009F74`): the patient's usage hours. It is counted elsewhere (`0x080D5B2A`) and **is not
changed by this patch**.

### 3.2 The firmware's setter

`0x08066EB2` sets a numeric variable given its table index (r0) and the new value (r1):

```
08066EB2  10 b5        push    {r4, lr}
08066EB4  8e b0        sub     sp, #0x38
08066EB6  0c 00        movs    r4, r1
08066EB8  00 22        movs    r2, #0
08066EBA  01 00        movs    r1, r0
08066EBC  09 b2        sxth    r1, r1
08066EBE  00 a8        add     r0, sp, #0
08066EC0  05 f0 33 fc  bl      #0x806c72a          open the variable
08066EC4  05 f0 21 fd  bl      #0x806c90a          lock
08066EC8  21 00        movs    r1, r4
08066ECA  00 a8        add     r0, sp, #0
08066ECC  05 f0 60 fd  bl      #0x806c990          write
08066ED0  01 23        movs    r3, #1
08066ED2  01 22        movs    r2, #1
08066ED4  00 21        movs    r1, #0
08066ED6  00 a8        add     r0, sp, #0
08066ED8  03 f0 af ff  bl      #0x806ae3a          notify
08066EDC  00 a8        add     r0, sp, #0
08066EDE  05 f0 67 fc  bl      #0x806c7b0          close
08066EE2  0e b0        add     sp, #0x38
08066EE4  10 bd        pop     {r4, pc}
```

It opens, locks and notifies exactly as the counting routine does. This is the routine the patch
calls three times with the value 0.

### 3.3 The end of the Settings list and the Restore Defaults button

The clinical Settings list is built once, with all its rows; which rows are shown depends on the
mode and on the state of each row. Its last rows are appended by this code (r4 is the list):

```
0806281E  0c 20        movs    r0, #0xc
08062820  01 f0 9c fa  bl      #0x8063d5c          allocate the action object
08062824  00 28        cmp     r0, #0
08062826  06 d0        beq     #0x8062836
08062828  03 22        movs    r2, #3
0806282A  40 f2 a1 21  movw    r1, #0x2a1
0806282E  01 f0 d3 f9  bl      #0x8063bd8          action: set variable 0x2A1 (ZUI) to 3
08062832  07 00        movs    r7, r0
08062834  00 e0        b       #0x8062838
08062836  00 27        movs    r7, #0
08062838  1c 20        movs    r0, #0x1c
0806283A  01 f0 8f fa  bl      #0x8063d5c          allocate the button
0806283E  00 28        cmp     r0, #0
08062840  07 d0        beq     #0x8062852
08062842  00 97        str     r7, [sp]
08062844  40 f2 15 23  movw    r3, #0x215
08062848  00 22        movs    r2, #0
0806284A  50 21        movs    r1, #0x50
0806284C  02 f0 1f ff  bl      #0x806568e          button with string 80 "Restore Defaults"
08062850  00 e0        b       #0x8062854
08062852  00 20        movs    r0, #0
08062854  01 00        movs    r1, r0
08062856  20 00        movs    r0, r4
08062858  02 f0 18 fb  bl      #0x8064e8c          scrollbar_add_item(list, button)
```

The same pattern follows for Erase Data (string 81, ZUI = 2, appended at `0x08062896`) and for
About (appended at `0x080628D2`).

A button (`0x0806568E`, method table `0x080F3A90`) draws its text and a ">" icon; pressing it runs
its action object. The ">" is drawn by `0x0806564E`, which asks the item whether it is enabled
(method 13) and then draws one of two icons at the right edge of the row with `0x0806E3E8`:
`0x080F5280` (enabled) or `0x080F3E54` (disabled).

### 3.4 The factory confirmation window, and why it is not reused

The Restore Defaults button does not ask anything itself. Its action only writes 3 to the command
variable ZUI. From there the factory firmware goes through a chain of fixed tables:

- the change routine of ZUI (`0x08075FC0`) stamps one of six numeric variables (index `0x18E` +
  command);
- a watcher (class `0x080F7484`, tables at `0x080D307C` and `0x080D3468`, six records each) sees
  the stamp and sets the variable CNM (`0x0288`, seven values) to the number of the question;
- the dialog (class `0x080F5450`) shows "Are you sure?" (string 158) with the text of that
  question (table `0x080D3408`: Erase all data?, Restore factory defaults?, Cancel Learn
  Targets?, Stop therapy?, …) and the answers No and Yes;
- Yes writes CMT (`0x0289`) = 1; the watcher then writes the variable that executes the command.

Every table of that chain has exactly as many records as there are factory questions, the limits
are constants in several shared routines, and the dialog objects live in 14 fixed slots of the
external RAM. Adding a seventh question would mean changing those shared routines and the RAM
layout. Reusing one of the six questions with another text would let the watcher run the factory
action of that question.

The patch therefore does not touch that chain. It asks for the confirmation with the other
standard page of the menu, the option page (next section).

### 3.5 The option item

An item bound to an option variable is created by `0x08065D54(variable id, 0)`. Its row shows the
name string of the variable at the left and the string of the current option at the right.
Pressing the dial on it opens a page with the name of the variable as title, a "Cancel" row and
one row per option, the current one marked; the dial starts on the current option.

The item is an object whose first word points at its method table, `0x080F3714` (31 entries). The
entries that matter here:

| Entry | Factory routine | What it does |
|---|---|---|
| 13 | `0x0806E500` | answers whether the item is enabled |
| 18 | `0x08065BD8` | the dial was pressed on the row: opens the option page |
| 19 | `0x08065BF0` | the option page has closed (choice stored, or cancelled): gives the display back to the list |
| 20 | `0x0806E5C2` | selects the drawing colours for the state of the row |
| 23 | `0x0806E620` | draws the name |
| 24 | `0x0806E688` | draws the current option at the right edge |

The patch of the *Col. Palette* package already uses this object in the same way (a private copy
of the method table with entry 19 replaced, to act when the page closes).

### 3.6 The factory "Complete" window, and the Reminder notification

After Erase Data the factory firmware shows a window with a tick icon, the title "Complete", the
text "Data erased" and an OK button. It is one of a family of notification windows. Each of them
watches one option variable; when the variable is not 0, the window shows the record of that
number from a table of 16-byte records {number, text string, title string, icon, extra}. The
directory of these tables is at `0x080D3800` (8-byte records: variable id, number of records,
table). Two of its entries:

```
080D3830  86 02 0a 00 50 35 0d 08
080D3860  6e 02 04 00 b0 37 0d 08
```

Variable `0x0286` with 10 records at `0x080D3550`, and variable `0x026E` with 4 records at
`0x080D37B0`. The first record of the first table is the Data erased window (text string 175,
title string 157 "Complete", icon `0x080EA71C`):

```
080D3550  01 00 00 00 af 00 9d 00 1c a7 0e 08 00 00 00 00
```

The ten records of variable `0x0286` are all used by factory functions. The four records of
variable `0x026E` are the four **Reminder** notifications, with the title string 159 and the text
strings 183 to 186. The base image has no Reminders: airbreak-plus
removes the feature and gives its variables and strings to other uses, so this window is never
shown in these images. Its fourth record:

```
080D37E0  04 00 00 00 ba 00 9f 00 60 9c 0e 08 00 00 00 00
```

Both windows are built by the same constructor (`0x080727AA`, called at `0x080689FA` and
`0x08068D0C`), with an OK button whose action writes 0 to the notification variable and 1 to an
acknowledge variable (`0x0286` / `0x02A2`, and `0x026E` / `0x026F`).

The Reminder notification has a small manager object (constructor `0x08072194`, method table
`0x080F7604`). It does not take requests through variable `0x026E`: it owns that variable. It
looks at the bit-field variable `0x0206`, which has one bit per reminder that is due, through this
table of four 12-byte records {variable, bit, notification number}:

```
080D3370  06 02 00 00 00 00 00 00 01 00 00 00 06 02 00 00 01 00 00 00 02 00 00 00
080D3388  06 02 00 00 02 00 00 00 03 00 00 00 06 02 00 00 03 00 00 00 04 00 00 00
```

- `0x080721C6` returns the first record whose bit is set, or -1.
- `0x080721FC` (show) writes the notification number of that record to variable `0x026E`.
- `0x0807226E` (periodic pass): when the acknowledge variable `0x026F` is 1 it clears it and clears
  the bit of the notification that was shown; then, if no bit is set, it writes 0 to `0x026E`.

So writing `0x026E` directly would be undone by the manager at its next pass. The way to get the
window, and to have OK dismiss it for good, is the factory way: set the bit. The bits of such a
variable are written through an accessor object (`0x0806F4A8` open, `0x0806F4EE` lock, `0x0806F59A`
set a bit, `0x0806F5AA` clear a bit, `0x0806AE3A` notify, `0x0806F4E0` close); the manager clears
its bit with exactly these calls at `0x080722AE`–`0x080722EE`. Variable `0x0206` is the tenth
variable of its table (index 9 = `0x0206` − `0x01FD`); its descriptor has the mask `0x0F` (four
bits) and no link to a stored group. The bit itself is written through the bit-band alias of the
RAM (`0x0807A8C4`).

## 4. What the patched firmware does

- The list builder creates one more item, an option item of variable RXH (`0x023E`), and appends
  it just before the Restore Defaults button. RXH is one of the reminder variables that the base
  image no longer uses (airbreak-plus removes the Reminders feature and keeps its variables for
  custom settings). It gets the name "Res Run Hours" and the two factory option strings No (327)
  and Yes (328). Its value is 0 (No) except for the moment between choosing Yes and the reset.
- The item gets a private copy of the factory method table with two entries replaced:
  - entry 24 → `rh_draw_value`: instead of the word "No" it draws the ">" icon of a button, with
    the same routine and the same two icons the factory buttons use. The row therefore looks like
    Restore Defaults, Erase Data and About.
  - entry 19 → `rh_leave_edit`: when the option page closes, if the stored choice is Yes it calls
    the firmware's setter `0x08066EB2` with the value 0 for the indices `0xBD`, `0xBE` and `0xBF`
    (MHR, MHS, MHU), puts the choice back to No and sets bit 3 of variable `0x0206`; then it runs
    the factory routine of entry 19.
- Bit 3 of variable `0x0206` is the fourth Reminder notification (section 3.6). Its record is
  rewritten: title "Complete" (string 157), the tick icon of the Data erased window, and a new text
  string, "Run Hours Reseted". The factory manager then shows the window, and when OK is pressed it
  clears the bit, so the window is shown once per reset. Nothing of the manager, of the window or
  of the other three records is changed.
- Everything else is the factory option item: pressing the dial on the row opens the page "Res
  Run Hours" with Cancel, No (marked, and where the dial starts) and Yes. Pressing the dial
  without turning it answers No. Cancel and No leave RXH at 0, so nothing is written.
- The item has no mode condition: it is shown in every therapy mode, like Restore Defaults.
- Nothing is changed in the counting routine, in the variables' descriptors, in the factory
  confirmation chain or in Restore Defaults, Erase Data and About. The Data erased window and its
  table are not touched.

## 5. Changes to the image

All addresses are flash addresses; the file offset is the address minus `0x08000000`.

| Address | Bytes | Region id | Before | After |
|---|---|---|---|---|
| `0x08004758` | 1 | `string_159_max_len` | `0c` | `11` |
| `0x0800895E` | 1 | `var_name_string` | `de` | `9f` |
| `0x08008968` | 2 | `var_option_strings` | `de00` | `4701` |
| `0x08021890` | 28 | `string_159_pointers` | `b8a50108c4a50108cca5010858890108d8a50108e8a50108f4a50108` | `72ff030860ff030850ff030840ff030830ff030820ff030810ff0308` |
| `0x0803D600` | 271 | `confirm_text` | `ff` × 271 | `string record, index array, pointers, texts / section 5.5` |
| `0x0803FB00` | 248 | `payload_code` | `ff` × 248 | `payload/reshour_code.bin` |
| `0x0803FF10` | 112 | `texts` | `ff` × 112 | `UTF-8 text / section 5.2` |
| `0x08061FBA` | 1 | `list_capacity` | `4f` | `50` |
| `0x08062858` | 4 | `hook_restore_defaults` | `02f018fb` | `ddf7a0f9` |
| `0x080D37E4` | 8 | `confirm_record` | `ba009f00609c0e08` | `74729d001ca70e08` |

Plus the checksums of the two blocks that change (section 7). In total 658 bytes differ, 4 of them
checksum bytes.

### 5.1 `0x0800895E`, `0x08008968` — the variable

The descriptor of RXH is the 20-byte record at `0x08008958`. Before:

```
08008958  07 00 00 00 08 01 de 00 00 02 00 00 03 00 00 00 de 00 00 00
```

Offset 4 is the link to the persistent group, offset 6 the name string, offset 8 the default,
offset 9 the number of options, offset 0x0C the mask of allowed options, offset 0x10 the string of
the first option. String 222 (`de 00`) is an empty string. After:

```
0800895E  9f 00
08008968  47 01 00 00
```

Name string 159 (`0x9F`), option strings from 327 (`0x0147`): 327 "No" for value 0, 328 "Yes" for
value 1. These two are factory strings, in this order, so nothing had to be written for them. The
default (0), the group link, the number of options and the mask are not changed.

### 5.2 `0x08004758`, `0x08021890`, `0x0803FF10` — the text

Each string has an 8-byte record in the string directory (maximum length, then a pointer to its
per-language index array); the index array selects entries of the raw table of text pointers,
whose base is `0x0801FAD0`. String 159 uses the raw entries 1904 to 1910 (the 7 pointers at
`0x08021890`–`0x080218AB`), in the language order of the image (English, French, German, Italian,
Spanish, Portuguese, Dutch).

String 159 belonged to the Reminders feature (the word "Reminder"). The build checks that nothing
refers to it in the input image, with the scan the airbreak-plus patcher uses before it reuses a
string: the name, units and option strings of every variable descriptor, and configuration table
5.

The 7 pointers are redirected to new NUL-terminated UTF-8 texts written in erased flash at the top
of the configuration block (`0x0803FF10`–`0x0803FF7F`). The old texts are left where they were.
The maximum length of the string goes from 12 to 17 (`0x08004758`).

| | English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|---|
| Was | Reminder | Rappel | Erinnerung | Promemoria | Recordatorio | Lembrete | Herinnering |
| Factory name of the meter (string 84) | Run Hrs | H fonct. | Betriebsstd. | Ore acceso | Hs func | Hrs Funcion | Draaiuren |
| Now | Res Run Hours | Réinit. h fonct. | Reset Betr.std. | Azz. ore acceso | Reinic. hs func | Reset Hrs Func. | Reset draaiuren |
| At | `0x0803FF72` | `0x0803FF60` | `0x0803FF50` | `0x0803FF40` | `0x0803FF30` | `0x0803FF20` | `0x0803FF10` |

Each name is built on the name the factory firmware gives the meter in that language (string 84,
"Run Hrs"), abbreviated so that it fits in one row next to the ">". The build checks that every
character of the seven names already occurs in factory texts of the same language.

```
0803FF72  52 65 73 20 52 75 6e 20 48 6f 75 72 73 00
0803FF20  52 65 73 65 74 20 48 72 73 20 46 75 6e 63 2e 00
```

The same string is the label of the row and the title of the confirmation page.

### 5.3 `0x08061FBA` — list capacity

```
08061FBA  4f 22        movs    r2, #0x4f        ->   08061FBA  50 22        movs    r2, #0x50
```

r2 is the capacity passed to the list constructor (`bl 0x08065358` at `0x08061FBE`). The list gets
one more slot for the new item.

### 5.4 `0x08062858` — the menu hook

```
08062858  02 f0 18 fb  bl      #0x8064e8c       ->   08062858  dd f7 a0 f9  bl      #0x803fb9c
```

At this call r0 is the list and r1 the Restore Defaults button just created (section 3.3).
`rh_menu_hook` (`0x0803FB9C`) appends the new item and then the Restore Defaults button. The
calling code is otherwise untouched; `scrollbar_add_item` (`0x08064E8C`) itself is not modified.

### 5.5 `0x0803D600` — the text of the Complete window

A new string, added the way the firmware's own string tables are laid out. Each string has an
8-byte record in the string directory at `0x08004260`; the routine that reads a text
(`0x0806D0CA`) computes the record address as directory + 8 × id and does not check the id against
the size of the directory, nor the text index against the size of the raw pointer table
(`0x0801FAD0`). A record written in erased flash above the directory is therefore a valid string:

| Range | Content |
|---|---|
| `0x0803D600`–`0x0803D607` | the record: maximum length 41, pointer to the index array. Its id is (`0x0803D600` − `0x08004260`) / 8 = **29300** (`0x7274`) |
| `0x0803D610`–`0x0803D61F` | index array, one 16-bit raw index per language: 30420 to 30426 |
| `0x0803D620`–`0x0803D63B` | the 7 text pointers; raw index = (address − `0x0801FAD0`) / 4 |
| `0x0803D640`–`0x0803D70E` | the texts, NUL-terminated UTF-8 |

```
0803D600  29 00 00 00 10 d6 03 08
0803D610  d4 76 d5 76 d6 76 d7 76 d8 76 d9 76 da 76 00 00
0803D620  40 d6 03 08 52 d6 03 08 7c d6 03 08 9c d6 03 08
0803D630  b7 d6 03 08 dd d6 03 08 fc d6 03 08
0803D640  52 75 6e 20 48 6f 75 72 73 20 52 65 73 65 74 65 64 00
```

| | English | French | German | Italian | Spanish | Portuguese | Dutch |
|---|---|---|---|---|---|---|---|
| Factory "Data erased" (string 175) | Data erased | Suppression des données réussie | Daten gelöscht. | Dati cancellati | Datos borrados | Dados apagados | Gegevens gewist. |
| New text | Run Hours Reseted | Heures de fonctionnement réinitialisées | Betriebsstunden zurückgesetzt. | Ore di accensione azzerate | Horas de funcionamiento restablecidas | Horas de funcionamento zeradas | Draaiuren gereset. |
| At | `0x0803D640` | `0x0803D652` | `0x0803D67C` | `0x0803D69C` | `0x0803D6B7` | `0x0803D6DD` | `0x0803D6FC` |

The English text is the wording asked for. The other six follow the factory style of the Data
erased text of each language and the factory term for the meter (string 84). The build checks that
every character of the seven texts already occurs in factory texts of the same language.

The range `0x0803D600`–`0x0803D7FF` is erased in the three input images.

### 5.6 `0x080D37E4` — the fourth Reminder record becomes the Complete window

```
080D37E0  04 00 00 00 ba 00 9f 00 60 9c 0e 08 00 00 00 00   ->   080D37E0  04 00 00 00 74 72 9d 00 1c a7 0e 08 00 00 00 00
```

Text string 186 → 29300 (`0x7274`), title string 159 → 157 ("Complete"), icon `0x080E9C60` →
`0x080EA71C`: title and icon are now those of the factory Data erased record at `0x080D3550`. The
number of the record (4) and its last word are not changed. Records 1 to 3 of the table keep their
content; they are never shown, because nothing sets their bits.

## 6. The payload

`payload/reshour_code.bin` is 248 bytes at `0x0803FB00`–`0x0803FBF7`. It is the same in the three
variants.

### 6.1 Where it is

As explained in the README of the *Auto Light* package (section 6.1), the flash below the
airbreak-plus payload area that the earlier packages use for code is full, so the code of the
later packages is placed in the configuration block (`0x08004000`–`0x0803FFFF`), whose upper part
is erased in the factory image. That part now holds, from the top down: the texts of all packages
(growing downwards from `0x0803FFFD`), the Auto Light code at `0x0803FC00`, this code at
`0x0803FB00`–`0x0803FBF7`, the KPAP code at `0x0803F400`–`0x0803FA9B` and, further down, the new
string of this package at `0x0803D600`–`0x0803D70E` (section 5.5). The ranges
`0x0803FB00`–`0x0803FBFF` and `0x0803D600`–`0x0803D7FF` are erased in all three input images. It is ordinary flash: the processor
executes from it as from any other flash address, and the block has its own checksum, which the
patch tool recomputes.

### 6.2 `rh_menu_hook`

```
0803FB9C  2d e9 f0 41  push.w  {r4, r5, r6, r7, r8, lr}
0803FBA0  06 46        mov     r6, r0              list
0803FBA2  0f 46        mov     r7, r1              Restore Defaults button
0803FBA4  40 f2 3e 20  movw    r0, #0x23e          RXH
0803FBA8  00 21        movs    r1, #0
0803FBAA  26 f0 d3 f8  bl      #0x8065d54          create the option item
0803FBAE  04 46        mov     r4, r0
0803FBB0  b0 b1        cbz     r0, #0x803fbe0      no item: only append Restore Defaults
0803FBB2  d0 f8 00 80  ldr.w   r8, [r0]            its method table
0803FBB6  0d 4b        ldr     r3, [pc, #0x34]     0x080F3714
0803FBB8  98 45        cmp     r8, r3
0803FBBA  0d d1        bne     #0x803fbd8          not the expected class: leave it as it is
0803FBBC  7c 20        movs    r0, #0x7c
0803FBBE  24 f0 cd f8  bl      #0x8063d5c          allocate 31 × 4 bytes
0803FBC2  05 46        mov     r5, r0
0803FBC4  40 b1        cbz     r0, #0x803fbd8      no memory: leave the factory table
0803FBC6  7c 22        movs    r2, #0x7c
0803FBC8  41 46        mov     r1, r8
0803FBCA  28 f0 af fc  bl      #0x806852c          copy the factory table
0803FBCE  08 4b        ldr     r3, [pc, #0x20]
0803FBD0  2b 66        str     r3, [r5, #0x60]     entry 24 = rh_draw_value
0803FBD2  08 4b        ldr     r3, [pc, #0x20]
0803FBD4  eb 64        str     r3, [r5, #0x4c]     entry 19 = rh_leave_edit
0803FBD6  25 60        str     r5, [r4]            the item uses the private table
0803FBD8  21 46        mov     r1, r4
0803FBDA  30 46        mov     r0, r6
0803FBDC  25 f0 56 f9  bl      #0x8064e8c          scrollbar_add_item(list, new item)
0803FBE0  39 46        mov     r1, r7
0803FBE2  30 46        mov     r0, r6
0803FBE4  bd e8 f0 41  pop.w   {r4, r5, r6, r7, r8, lr}
0803FBE8  25 f0 50 b9  b.w     #0x8064e8c          scrollbar_add_item(list, Restore Defaults)
0803FBEC  14 37 0f 08
0803FBF0  6d fb 03 08
0803FBF4  01 fb 03 08
```

The three words at the end are the address of the factory method table and the Thumb addresses of
`rh_draw_value` and `rh_leave_edit`. The table is allocated with the allocator the menu builder
itself uses for every item (`0x08063D5C`), once, when the menus are built.

### 6.3 `rh_draw_value`

```
0803FB6C  38 b5        push    {r3, r4, r5, lr}
0803FB6E  05 68        ldr     r5, [r0]            method table of the item
0803FB70  04 46        mov     r4, r0
0803FB72  2b 6d        ldr     r3, [r5, #0x50]
0803FB74  98 47        blx     r3                  entry 20: colours for the state of the row
0803FB76  6b 6b        ldr     r3, [r5, #0x34]
0803FB78  20 46        mov     r0, r4
0803FB7A  98 47        blx     r3                  entry 13: enabled?
0803FB7C  05 4b        ldr     r3, [pc, #0x14]     0x080F5280, the ">" of an enabled button
0803FB7E  06 49        ldr     r1, [pc, #0x18]     0x080F3E54, the ">" of a disabled button
0803FB80  00 22        movs    r2, #0
0803FB82  90 42        cmp     r0, r2
0803FB84  18 bf        it      ne
0803FB86  19 46        movne   r1, r3
0803FB88  20 46        mov     r0, r4
0803FB8A  bd e8 38 40  pop.w   {r3, r4, r5, lr}
0803FB8E  2e f0 2b bc  b.w     #0x806e3e8          draw the icon at the right edge of the row
0803FB92  00 bf        nop
0803FB94  80 52 0f 08
0803FB98  54 3e 0f 08
```

The factory routine of entry 24 starts with the same call of entry 20 and then draws the text of
the current option; this one draws the icon instead, as the factory button does (section 3.3).

### 6.4 `rh_leave_edit`

```
0803FB00  30 b5        push    {r4, r5, lr}
0803FB02  05 46        mov     r5, r0              the item
0803FB04  89 b0        sub     sp, #0x24
0803FB06  40 f2 3e 20  movw    r0, #0x23e
0803FB0A  27 f0 5c fa  bl      #0x8066fc6          variable_get_by_id(RXH)
0803FB0E  01 28        cmp     r0, #1
0803FB10  04 46        mov     r4, r0
0803FB12  25 d1        bne     #0x803fb60          not Yes: nothing to do
0803FB14  00 21        movs    r1, #0
0803FB16  bd 20        movs    r0, #0xbd
0803FB18  27 f0 cb f9  bl      #0x8066eb2          MHR = 0
0803FB1C  00 21        movs    r1, #0
0803FB1E  be 20        movs    r0, #0xbe
0803FB20  27 f0 c7 f9  bl      #0x8066eb2          MHS = 0
0803FB24  00 21        movs    r1, #0
0803FB26  bf 20        movs    r0, #0xbf
0803FB28  27 f0 c3 f9  bl      #0x8066eb2          MHU = 0
0803FB2C  00 21        movs    r1, #0
0803FB2E  40 f2 3e 20  movw    r0, #0x23e
0803FB32  27 f0 a4 f9  bl      #0x8066e7e          variable_set_by_id(RXH, 0): back to No
0803FB36  00 22        movs    r2, #0
0803FB38  09 21        movs    r1, #9              index of variable 0x0206
0803FB3A  01 a8        add     r0, sp, #4          accessor object on the stack (28 bytes)
0803FB3C  2f f0 b4 fc  bl      #0x806f4a8          open
0803FB40  2f f0 d5 fc  bl      #0x806f4ee          lock
0803FB44  00 22        movs    r2, #0
0803FB46  03 21        movs    r1, #3
0803FB48  01 a8        add     r0, sp, #4
0803FB4A  2f f0 26 fd  bl      #0x806f59a          set bit 3: the Complete window is due
0803FB4E  01 a8        add     r0, sp, #4
0803FB50  23 46        mov     r3, r4
0803FB52  22 46        mov     r2, r4
0803FB54  00 21        movs    r1, #0
0803FB56  2b f0 70 f9  bl      #0x806ae3a          notify (0, 1, 1)
0803FB5A  01 a8        add     r0, sp, #4
0803FB5C  2f f0 c0 fc  bl      #0x806f4e0          close
0803FB60  28 46        mov     r0, r5
0803FB62  09 b0        add     sp, #0x24
0803FB64  bd e8 30 40  pop.w   {r4, r5, lr}
0803FB68  26 f0 42 b8  b.w     #0x8065bf0          the factory routine of entry 19
```

The five calls from `0x0803FB3C` to `0x0803FB5C` are the ones the factory manager uses to clear the
same kind of bit (`0x080722B8`–`0x080722EE`), with "set" in place of "clear".

### 6.5 Firmware functions called

| Address | Name | Use |
|---|---|---|
| `0x08063D5C` | (allocator of the menu builder) | memory for the private method table |
| `0x0806852C` | (memory copy) | copies the factory method table |
| `0x08065D54` | (item bound to an option variable) | creates the item |
| `0x08064E8C` | `scrollbar_add_item` | appends an item to a list |
| `0x08066FC6` | `variable_get_by_id` | reads RXH |
| `0x08066E7E` | `variable_set_by_id` | puts RXH back to No |
| `0x08066EB2` | (numeric setter by table index) | writes 0 to MHR, MHS and MHU |
| `0x08065BF0` | (option item, entry 19) | the factory "page closed" routine |
| `0x0806E3E8` | (icon at the right edge of a row) | draws the ">" |
| `0x0806F4A8`, `0x0806F4EE`, `0x0806F59A`, `0x0806F4E0` | (accessor of a bit-field variable: open, lock, set a bit, close) | sets bit 3 of variable `0x0206` |
| `0x0806AE3A` | (notify) | tells the firmware the variable changed |

The payload writes no RAM itself besides the stack and the 124 bytes it allocates for the method
table. The three meters, RXH and the bit of variable `0x0206` (RAM word `0x2001FF4C`) are written
only through the firmware's own routines.

## 7. Checksums

Two of the three blocks of the image change: the configuration block (variable descriptor, string
record, text pointers, texts, payload, the new string) and the code block (list capacity, one
call, one notification record). Each block
ends with a CRC-16/CCITT over the block, stored so that the CRC of the whole block is zero.

| Block | Range | Checksum at | Before → after |
|---|---|---|---|
| Configuration | `0x08004000`–`0x0803FFFF` | `0x0803FFFE` | `dbb8` → `32ca` |
| Code | `0x08040000`–`0x080FFFFF` | `0x080FFFFE` | `54fa` → `aa67` |

## 8. Testing

Nothing was written to a device. Everything below was run on a PC.

### 8.1 The injected routines, in Unicorn (`tools/unit_test_reshour.py`)

```
python tools/unit_test_reshour.py <image> [--ram <snapshot.bin>]
```

**Part A** needs a copy of the device RAM (`0x20000000`, 128 KiB) taken while the firmware runs;
the one used here was written by the emulator (`--dump-ram-path`) and is not part of the package.
On that RAM the injected `rh_leave_edit` is executed together with the firmware's own
`variable_get_by_id`, `variable_set_by_id` and numeric setter `0x08066EB2` — none of them replaced.
Only the factory routine of entry 19 (`0x08065BF0`), which needs the display, is replaced by a
stand-in. Before each run the three meters and HOU are loaded with non-zero values and the choice
is stored with the firmware's own `variable_set_by_id`.

| Choice | MHR | MHS | MHU | HOU (bystander) | RAM words that differ after the call |
|---|---|---|---|---|---|
| before | 4442400 s (1234 h) | 360000 s (100 h) | 7200000 s (2000 h) | 3600000 s (1000 h) | |
| No (or Cancel) | 4442400 | 360000 | 7200000 | 3600000 | none |
| Yes | 0 | 0 | 0 | 3600000 | `0x20009C74`, `0x20009C7C`, `0x20009C84`, `0x20010564` and `0x2001FF4C` |

`0x20010564` is the state word of RXH itself (the test finds it by storing No and then Yes): it
goes back from Yes to No. `0x2001FF4C` is the word of variable `0x0206`: it goes from 0 to 8 (bit
3). The firmware writes that bit through the bit-band alias of the RAM (`0x223FE98C`), which the
test machine reproduces. The three writes of 0 come from the firmware's setter (program counter
`0x0806B38E`). In both runs the factory routine of entry 19 is reached once, with the item.

**Part B** runs `rh_menu_hook` with stand-ins for item creation, allocation and append:

| Case | Result |
|---|---|
| normal | two appends, the new item first, then Restore Defaults; the item's table is a copy of the factory table with entry 19 = `0x0803FB01` and entry 24 = `0x0803FB6D`, the other 29 entries equal |
| allocation fails | both appended; the item keeps the factory table (it would then be a plain No / Yes setting without effect) |
| item creation fails | only Restore Defaults is appended |
| item of another class | both appended; table untouched, nothing allocated |

**Part C** runs `rh_draw_value`: the colour method is called first, then the icon routine with
`0x080F5280` for an enabled item and `0x080F3E54` for a disabled one.

**Part D** (same RAM copy) runs the factory Reminder manager of section 3.6 around `rh_leave_edit`,
with none of its routines replaced: the object is built with the factory constructor
`0x08072194`, and its methods are taken from the factory method table.

| Step | Result |
|---|---|
| record 4 of the table at `0x080D37B0`, read from the image | text string 29300, title string 157, icon `0x080EA71C`; the factory Data erased record has the same title and icon |
| before Yes | the manager has nothing to show; bits of `0x0206` = 0 |
| after Yes | bits of `0x0206` = `0x8`; the manager has something to show; asked to show it, it writes **4** to variable `0x026E` |
| after OK (the window's own action: `0x026E` = 0 and `0x026F` = 1) and one pass of the manager | bits of `0x0206` = 0; nothing to show; `0x026E` = 0; `0x026F` = 0 |
| control: choice No | bits of `0x0206` = 0; nothing to show |

All checks pass on the three patched images, and on v24 and v25 (the images of the *APAP Lowenstein* package built on v22h and v23h). An image without the patch is reported as such: the
call at `0x08062858` goes to `scrollbar_add_item` and `0x0803FB00`–`0x0803FBF7` is erased, so
there is no code in it that writes the meters from the menu.

### 8.2 Emulator (screenshots in `screens/`)

The runs of this section down to "The Complete window" were made with the first build of this
package, which had no Complete window (outputs `b15194da…`, `b526ef9b…`, `c83d5d6e…`). The list,
the page and the reset are the same code in the present build except for the added calls of
section 6.4; the instruction counts quoted are those of that build.

The images were run headless in the project's STM32 emulator, driven by scripted dial and key
presses: clinical menu, Settings, then the dial turned down to the end of the list. The emulator
logs every write to the three RAM words `0x20009C74`, `0x20009C7C` and `0x20009C84`
(`--watch-write`), with the instruction count and the program counter.

**The list.**

| Image | End of the Settings list | Screenshot |
|---|---|---|
| v23 (no patch) | … Temp. Units, Height Units, Restore Defaults, Erase Data, About | `00` |
| v23h | … Temp. Units, Height Units, **Res Run Hours >**, Restore Defaults >, Erase Data >, About > | `01`, `02` |
| v22h | … Temp. Units, Height Units, **Res Run Hours >**, Restore Defaults > | `23`, `26` |
| base (no patch) | … Temp. Units, Restore Defaults, Erase Data, About, Height Units | `27` |
| base + Res Run Hours | … Temp. Units, **Res Run Hours >**, Restore Defaults >, Erase Data >, About >, Height Units | `28`, `31`, `32` |

In v23h the new row is reached with 25 steps of the dial from the top of the list, where v23 has
Restore Defaults; every row that v23 shows is still there, one step further down for the last
three.

**Modes** (v23h; Mode changed in the same run, then the dial turned to the end of the list):

| Mode | End of the list | The page opens | Screenshots |
|---|---|---|---|
| ASV (the mode of all the other runs) | Height Units, **Res Run Hours >**, Restore Defaults >, Erase Data >, About > | yes | `01`, `02`, `03` |
| CPAP | the same five rows | yes | `12`, `13`, `14` |
| APAP | the same five rows | yes | `15`, `16` |
| S | the same five rows | yes | `17`, `18` |
| iVAPS | the same five rows | yes | `19`, `20` |
| AutoSet for Her | the same five rows | yes | `21`, `22` |

The Mode list of this image has twelve entries, from CPAP (first) to AutoSet for Her (last):
CPAP, AutoSet, APAP, S, ST, T, VAuto, ASV, ASVAuto, iVAPS, PAC, AutoSet for Her. Six were run: the
first, the last and four in between. The item has no mode condition (section 4), so the other six
were not run.

**The confirmation.** One run per image, with these key presses on the new row, a screenshot after
each (instruction counts in millions; the base run is 60 M earlier throughout, its row being one
step higher):

| At | Key | What the screen shows afterwards | Screenshot (v23h) |
|---|---|---|---|
| 3120 | dial pressed | page "Res Run Hours": Cancel, No (marked, under the dial), Yes | `03` |
| 3280 | dial pressed | back in the list: the answer was No | `04` |
| 3440, 3600 | dial pressed, one step up | the page, Cancel under the dial | `05` |
| 3760 | dial pressed | back in the list: cancelled | `06` |
| 3920, 4080 | dial pressed, one step down | the page, Yes under the dial | `07` |
| 4240 | dial pressed | back in the list: the answer was Yes | `08` |
| 4400 | dial pressed | the page again, No marked: the choice went back to No | `09` |
| 4560, 4720 | one step up, dial pressed | back in the list | |
| 4880 | one step down | Restore Defaults selected | `10` |
| 5040 | dial pressed | the factory window "Are you sure? Restore factory defaults?" with No and Yes | `11` |

Writes to the three meter words in the whole run:

| Image | During start-up | After No (3280) | After Cancel (3760) | After Yes (4240) | After the second Cancel |
|---|---|---|---|---|---|
| v23h | 9 | none | none | 3, at 4 263 835 722, 4 263 836 302 and 4 263 836 882 | none |
| v22h | 9 | none | none | 3, at the same three counts | none |
| base + Res Run Hours | 9 | none | none | 3, at 4 207 397 314, 4 207 397 894 and 4 207 398 474 (Yes at 4180) | none |

- The nine start-up writes are the same in every image, patched or not: three when the RAM is
  cleared (program counter `0x08063BB8`) and six when the variables are initialised
  (`0x0806CE46`), all within the first 22 M instructions. A control run of the base image without
  the patch (3000 M instructions, therapy started) has these nine writes and no other.
- The three writes after Yes are one per meter, value 0, about 24 M instructions after the key
  press, all from program counter `0x0806B38E`: the same instruction that writes the value in the
  Unicorn run of the firmware's setter (section 8.1).
- No and Cancel write nothing. Twelve writes in total in each run; no fault was logged.
- Restore Defaults still opens its factory confirmation window in the patched images (`11`), as
  in v23 without the patch.

The meters are 0 during the whole run (see section 8.4), so what the emulator shows is that the
writes happen, when they happen and where they come from; that a non-zero value becomes 0 is shown
in section 8.1.

| Screenshot | What it shows |
|---|---|
| `00_v23_Settings_end_without_the_patch.png` | v23: Height Units, then Restore Defaults (25 steps down) |
| `01_v23h_Res_Run_Hours_below_Height_Units.png` | v23h: the new row at the same position, with its ">" |
| `02_v23h_end_of_the_list.png` | v23h: Height Units, Res Run Hours, Restore Defaults, Erase Data, About |
| `03_v23h_confirmation_page.png` | v23h: the page, No marked |
| `04_v23h_back_in_the_list_after_No.png` | v23h: after answering No |
| `05_v23h_page_Cancel_highlighted.png` | v23h: the dial on Cancel |
| `06_v23h_back_in_the_list_after_Cancel.png` | v23h: after Cancel |
| `07_v23h_page_Yes_highlighted.png` | v23h: the dial on Yes |
| `08_v23h_back_in_the_list_after_Yes.png` | v23h: after answering Yes |
| `09_v23h_page_reopened_No_marked.png` | v23h: the page opened again, No marked |
| `10_v23h_Restore_Defaults_selected.png` | v23h: Restore Defaults below the new row |
| `11_v23h_Restore_Defaults_factory_confirmation.png` | v23h: the factory window of Restore Defaults |
| `12_v23h_Mode_CPAP.png` | v23h: Mode changed to CPAP |
| `13_v23h_CPAP_end_of_the_list.png` | v23h, CPAP: the new row selected, the last rows below it |
| `14_v23h_CPAP_confirmation_page.png` | v23h, CPAP: the page |
| `15_v23h_Mode_APAP.png` | v23h: Mode changed to APAP |
| `16_v23h_APAP_end_of_the_list.png` | v23h, APAP: the new row selected |
| `17_v23h_Mode_S.png` | v23h: Mode changed to S |
| `18_v23h_S_end_of_the_list.png` | v23h, S: the new row selected |
| `19_v23h_Mode_iVAPS.png` | v23h: Mode changed to iVAPS |
| `20_v23h_iVAPS_end_of_the_list.png` | v23h, iVAPS: the new row selected |
| `21_v23h_Mode_AutoSet_for_Her.png` | v23h: Mode changed to AutoSet for Her |
| `22_v23h_AutoSet_for_Her_end_of_the_list.png` | v23h, AutoSet for Her: the new row selected |
| `23_v22h_Res_Run_Hours_selected.png` | v22h: the new row below Height Units |
| `24_v22h_confirmation_page.png` | v22h: the page |
| `25_v22h_back_in_the_list_after_Yes.png` | v22h: after answering Yes |
| `26_v22h_Restore_Defaults_selected.png` | v22h: Restore Defaults below the new row |
| `27_base_Settings_end_without_the_patch.png` | Base image: Temp. Units, Restore Defaults, Erase Data, About, Height Units |
| `28_base_patched_Res_Run_Hours_selected.png` | Base + Res Run Hours: the new row below Temp. Units |
| `29_base_patched_confirmation_page.png` | Base + Res Run Hours: the page |
| `30_base_patched_back_in_the_list_after_Yes.png` | Base + Res Run Hours: after answering Yes |
| `31_base_patched_Restore_Defaults_selected.png` | Base + Res Run Hours: Restore Defaults below the new row |
| `32_base_patched_end_of_the_list.png` | Base + Res Run Hours: the last rows, Height Units at the end |

**The Complete window** (present build; images `a81dea66…`, `08131c45…`, `facbc48f…`). One run per
image, driven the same way: Settings, the dial turned down to Res Run Hours, then the keys below,
with a screenshot after each step. No fault was reported by the emulator in any of the three runs.

| Step | What the screen shows afterwards | Screenshot (v23h) |
|---|---|---|
| dial pressed on Res Run Hours | page "Res Run Hours": Cancel, No (marked), Yes | |
| one step down | Yes under the dial | `33` |
| dial pressed (Yes) | window with the tick icon, the title **Complete**, the text **Run Hours Reseted** and the button **OK** | `34` |
| nothing pressed, two more screenshots 160 M and 320 M instructions later | the same window, unchanged | `35` |
| dial pressed (OK) | back in the Settings list, Res Run Hours selected | `36` |
| nothing pressed, 160 M instructions later | the list, unchanged: the window does not come back | |
| one step down | Restore Defaults selected | `37` |

- It is the factory window of section 3.6: the frame, the tick icon, the title and the OK button
  are those of the Data erased window; only the text is new.
- The three runs give the same screens (the v22h and the base run are in `38` and `39`, `40`); in
  the base image the row above Res Run Hours is Temp. Units, as before.
- The screens after the answer No and after Cancel were shown with the first build (`04`, `06`)
  and were not run again; that these answers set no bit and ask for no window is shown in Unicorn
  (section 8.1, Part A and Part D), with the code of the present build.
- The same keys in v25 (the *APAP Lowenstein* package applied to v23h) give the same screens, byte
  for byte (`41`).

### 8.3 Package checks

- `apply_patch.py`: each variant applied to its input gives the output image byte for byte, and
  `--revert` gives the input back.
- `src/build_payload.py`: the payload rebuilt from `src/reshour.c` is identical to
  `payload/reshour_code.bin` in the three variants, and the hook instruction computed from the
  symbol address equals the one in each `patch.json`.
- `tools/check_stack.py`: for each variant it finds the chain of packages behind the input image
  by SHA-1 (down to the stock image) and checks that no region of this patch touches an injected
  block of any of them, that nothing of this patch lies in the airbreak-plus payload area, in the
  other airbreak-plus code caves for 0401 or in the ranges reserved for the other packages, that
  the code and the texts replace erased flash only, and that the hook instruction branches into
  the injected code. Result: OK for the three variants. It lists the sites that an earlier package
  also wrote: the two option-string bytes of the RXH descriptor (the base package cleared them
  when it took the variable from the Reminders feature) and the list capacity byte (raised by the
  base package and, in the v22 and v23 chains, by Roof 12cmH2O and KPAP). No package of the chains
  writes the notification record at `0x080D37E0` or the range `0x0803D600`–`0x0803D7FF`.
- `tools/check_readme.py`: the addresses and bytes quoted in this file match the images.

### 8.4 Not tested

- A real device. Nothing was flashed.
- The meters counting. In the emulator they stay at 0 (there is no blower), so the reset of a
  non-zero value was shown in Unicorn (section 8.1), and the emulator shows that the three writes
  happen on Yes and only then.
- Storage. The emulator has no stored data. That the zeroed values are kept after a power cycle
  relies on the firmware storing these variables as it does after every count; the patch writes no
  storage itself. Whether the firmware keeps another copy of the hours elsewhere (for example
  for the data it reports to a card or a modem) was not investigated.
- What other screens show. Which screens display these variables was not traced (the name string
  of MHR and MHU is "Run Hrs"); no screen with a non-zero value could be produced in the emulator.
- The translated names and the translated text of the Complete window on screen. Only English was
  displayed; the build checks that every character of the other six occurs in factory texts of the
  same language. How the longer texts (French, Spanish) wrap inside the window was not seen.
- The Complete window on a device. In the emulator it is drawn by the factory code; nothing was
  flashed.

## 9. Notes

- The reset is not reversible: the previous hours are not kept anywhere by the patch.
- The patient's usage hours ("Used Hrs", variable HOU) are not reset. Erase Data is the factory
  function for the patient data.
- The confirmation is the option page (Cancel / No / Yes), not the factory "Are you sure?" window
  (section 3.4). The answer No is the one under the dial when the page opens.
- The Complete window is the factory Reminder window with its fourth record rewritten (section
  3.6). It depends on the Reminders feature staying unused: an image in which the factory Reminders
  work again would show its fourth reminder with this title and text. The base image reuses the
  Reminder strings 183 to 186 for other texts, so it already depends on the same thing.
- The descriptor of variable `0x0206` has no link to a stored group, so the request for the window
  should not survive a power cycle: if the power is removed between Yes and OK, the meters are
  already 0 and the window is not expected to come back. This was not exercised.
- "Run Hours Reseted" is the English wording asked for by the owner of this project; standard
  English would be "Run hours reset". It is the text at `0x0803D640`, in the `confirm_text` region
  of `patch.json`.
- The payload is in the configuration block, not in the code block (section 6.1). Anything that
  rewrote only the configuration block with factory content would remove the payload while the
  call in the code block still points at it. The same already holds for the texts, the variable
  descriptors and the code of the earlier packages; the images are always written whole.
- airbreak-plus takes RXH, with the other reminder variables, into its pool for custom settings.
  At the commit the base image was built from (`8bdccf4d`) no feature is assigned to RXH. A later
  airbreak-plus build that assigns RXH to a feature would conflict with this patch.
- RXH is a member of the persistent group of the reminder variables. Its value is 1 only between
  the choice of Yes and the reset that follows at once, so the stored value is always No.

## 10. Rebuilding the payload

```
python src/build_payload.py
```

Needs `arm-none-eabi-gcc`, `objcopy` and `nm` (built with GCC 12.2, `-Os`). It compiles
`src/reshour.c` at `0x0803FB00` once per variant, with the firmware routines given as absolute
symbols, and compares the result with the stored payload and with the hook bytes of each
`patch.json`.

## 11. The v22 and v23 variants (`from_v22/`, `from_v23/`)

The variable, the strings, the hook, the payload and its address, the new string at `0x0803D600`
and the notification record are the same as in the base variant. What differs:

| What | Base variant | v22 variant (→ v22h) | v23 variant (→ v23h) |
|---|---|---|---|
| List capacity | 79 → 80 | 80 → 81 | 81 → 82 |
| Texts | `0x0803FF10`–`0x0803FF7F` | `0x0803FD0D`–`0x0803FD7C` | `0x0803FCEA`–`0x0803FD59` |
| English text at | `0x0803FF72` | `0x0803FD6F` | `0x0803FD4C` |
| Checksum, configuration | see section 7 | `06ec` before, `89bb` after | `0df2` before, `26ca` after |
| Checksum, code | see section 7 | `613b` before, `91ad` after | `7524` before, `2495` after |
| Row above the new item | Temp. Units | Height Units | Height Units |

In v22 and v23 the texts go below those of the earlier packages (Roof 12cmH2O, Col. Palette, Auto
Light and, in v23, KPAP). In v22 and v23 the call at `0x0806281A`, which in the base image appends
Temp. Units, goes to the airbreak-plus settings hook (moved there by the *Full iVAPS+AutoEPAP*
package), which appends Temp. Units and the custom settings, Height Units last; that is why the
new item comes right below Height Units there. In the base image the same hook is at the About
call (`0x080628D2`), so Height Units ends up below About.

v22h and v23h differ from each other only by the KPAP package. Applying *KairosPAP* `from_v22` to
v22h is not possible as it stands (the tool checks the SHA-1 of its input); v23h is built from v23.

## 12. Every address of the Res Run Hours feature

| Address | What |
|---|---|
| `0x08004758` | String 159 record: maximum length |
| `0x080063A0`, `0x080063BC`, `0x080063D8` | Descriptors of MHR, MHS, MHU (not changed) |
| `0x08008958` | Descriptor of RXH (variable `0x023E`): name at `+0x06`, option strings at `+0x10` |
| `0x08021890` | Raw text pointers of string 159 (7) |
| `0x0803D600` | New string 29300, the text of the Complete window: record, index array, 7 pointers, texts (to `0x0803D70E`) |
| `0x0803FB00` | `rh_leave_edit` (payload) |
| `0x0803FB6C` | `rh_draw_value` (payload) |
| `0x0803FB9C` | `rh_menu_hook` (payload) |
| `0x0803FF10` | New texts (base variant; `0x0803FD0D` in the v22 variant, `0x0803FCEA` in the v23 variant) |
| `0x08061FBA` | Capacity of the clinical Settings list |
| `0x08062858` | Call that appends Restore Defaults, now `bl rh_menu_hook` |
| `0x08062896`, `0x080628D2` | Calls that append Erase Data and About (not changed) |
| `0x08063BD8` | Action object "set a variable" (Restore Defaults: ZUI = 3) |
| `0x08063D5C` | Allocator of the menu builder |
| `0x08064E8C` | `scrollbar_add_item` |
| `0x0806564E` | Button: draws the ">" |
| `0x0806568E` | Button constructor (method table `0x080F3A90`) |
| `0x08065BD8` | Option item, entry 18: opens the option page |
| `0x08065BF0` | Option item, entry 19: the option page has closed |
| `0x08065D54` | Creates an item bound to an option variable |
| `0x08066E7E` | `variable_set_by_id` |
| `0x08066EB2` | Sets a numeric variable by table index |
| `0x08066FC6` | `variable_get_by_id` |
| `0x0806852C` | Memory copy |
| `0x08068CBA`, `0x08068CDA` | OK button of the Reminder window: `0x026E` = 0, `0x026F` = 1 (not changed) |
| `0x0806AE3A` | Notify after a variable was written |
| `0x0806D0CA` | Text of a string id (no check of the id against the directory size) |
| `0x0806F4A8`, `0x0806F4EE`, `0x0806F59A`, `0x0806F5AA`, `0x0806F4E0` | Bit-field variable accessor: open, lock, set a bit, clear a bit, close |
| `0x08072194`, `0x080721C6`, `0x080721FC`, `0x0807226E` | Reminder manager: constructor, due search, show, periodic pass (not changed) |
| `0x080727AA` | Constructor of a notification window (not changed) |
| `0x0807A8C4` | Writes one bit through the bit-band alias |
| `0x0806E3E8` | Draws an icon at the right edge of a row |
| `0x0806E688` | Option item, entry 24: draws the current option |
| `0x08075FC0` | Change routine of ZUI (factory confirmation chain, not changed) |
| `0x080C3D28` | Counts MHR, MHS and MHU (not changed) |
| `0x080D3370` | Table of the Reminder manager: {variable `0x0206`, bit, notification number} × 4 (not changed) |
| `0x080D3550` | Notification table of variable `0x0286`; record 1 = the Data erased window (not changed) |
| `0x080D37B0` | Notification table of variable `0x026E` (Reminders); record 4 at `0x080D37E0` rewritten |
| `0x080D3800` | Directory of the notification tables (not changed) |
| `0x080EA71C` | Tick icon of the Complete windows |
| `0x080F3714` | Method table of the option item (31 entries) |
| `0x080F3E54`, `0x080F5280` | The ">" icons: disabled, enabled |
| `0x20009C74`, `0x20009C7C`, `0x20009C84` | RAM: values of MHR, MHS, MHU (seconds) |
| `0x20009F74` | RAM: value of HOU, "Used Hrs" (not changed) |
| `0x2001FF4C` | RAM: bits of variable `0x0206` (bit 3 = the Complete window is due) |
