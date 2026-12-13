# All languages for SX567-0401 ASV

> **Nothing in this patch was run on a device.** It was tested in two emulators (section 8). The tools of
> this folder only produce files; nothing here writes to a machine.

## Revision 2026-12-12

The code and the texts of this package are unchanged. The six variants that start from the output of the *HFT*
package were rebuilt because that input changed (the packages before it in the chain were revised): the input is
now `e5988a2d3a25d1e88ec62d8a21f3763dc9675f7c`. The folders keep their names. The variant on the base image gives
the same output as before.

| Folder | Input | Output |
|---|---|---|
| `.` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` (base) | `290620af35544f5b361e8ac9d2d2291b24800da8` (unchanged) |
| `from_v29a/` (seven languages, Language row edited in place) | `e5988a2d…` | `85753eec2d2339c3a5b818105f1c1de1daf6130d` |
| `from_v29a_italiano/` (Italiano in place of Français, factory page) | `e5988a2d…` | `0cdd8cfa28c8d111bbf54b136d69e7b3cc3ffbeb` |
| `from_v29a_polski/` (English, Deutsch, Türkçe, Polski) | `e5988a2d…` | `91255fa747a39c751731d7fb2094d8199a82d108` |
| `from_v29a_fi/` (the columns of the Lumis 0204) | `e5988a2d…` | `2e3638dfac54e8c5592d3824bf0846911f2607d4` |
| `from_v29a_turkce_polski/` (the seven + Türkçe + Polski) | `e5988a2d…` | `db28eed65b9235547cfafea7bc382e9d06c4c977` |
| `from_v29a_universal/` (twelve languages) | `e5988a2d…` | `ee81764b7590a96527f4efa3b3a3e2b4c7f67a70` |

Run on this revision: apply / revert on the seven variants; `src/build_payload.py`; `tools/check_stack.py`;
`tools/unit_test_languages.py` on the outputs of `from_v29a/` and `from_v29a_italiano/` and
`tools/unit_test_language_pack.py` on the outputs of the four language packs (RESULT ALL OK on the six). The
emulator runs of section 8 were made on the earlier builds and were not repeated on these images. (The author's
own device images have one more step before the *HFT* package, which is not part of this collection; their hashes
are therefore not the ones given here.)

### Input images, and what this patch needs from airbreak-plus

No variant can be applied to a factory image; `apply_patch.py` refuses any input whose SHA-1 is not the expected
one. From a factory image the shortest path is:

| Step | SHA-1 |
|---|---|
| factory SX567-0401 image, ASV line (not distributed here) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| + package *Base iVAPS+AutoEPAP* (ASV model) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` |
| + this patch, variant `.` | `290620af35544f5b361e8ac9d2d2291b24800da8` |

The base image is the output of **airbreak-plus**
([m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus), MIT licence), which builds on
**Airbreak** ([osresearch/airbreak](https://github.com/osresearch/airbreak)); the *Base iVAPS+AutoEPAP* package
repackages that output as a byte-exact patch and lists the option set that produces it. The variant `.` changes
only factory code and data of the image plus one string the base package had redefined ("Target RH (%)");
airbreak-plus has an option of its own for languages (`--patch-unlock-languages`), which the base image was
built without. The language packs can only follow the *HFT* package of this collection: they need the Mode names
and the other strings the earlier packages added. A factory image patched with a smaller airbreak-plus option set
was not tried.

> **State of this document.** The sections below were written for the builds of 2026-11-23. Where they give the
> SHA-1 of an input or output image or its checksums, this section is the one that holds.

The firmware image SX567-0401 carries the complete text tables of **seven languages**, but the Language
setting of the Settings list offers only the ones the configuration of the machine allows (on the machine
this project emulates: English, Français, Español, Português). This patch makes it offer all seven:

| Number | Language | Before | After |
|---|---|---|---|
| 0 | English | offered | offered |
| 1 | Français | offered | offered |
| 2 | Deutsch | — | **offered** |
| 3 | Italiano | — | **offered** |
| 5 | Español | offered | offered |
| 7 | Português | offered | offered |
| 8 | Nederlands | — | **offered** |

"Before" is what the configuration of the emulated machine allows; another machine may allow a different
set. After the patch the setting offers the union of what the configuration allows and the seven
languages of the image.

**These seven are all the languages this image can show.** The Language setting has names for more
(Svenska, Dansk, Norsk, Suomi, Polski, Česky, Türkçe, Русский, 日本語, 中文 and two more variants of Español
and Português), but the image has no texts for them: each would need the whole set of about 365 factory
strings in that language, which exist only in other builds of the firmware. The patch never offers a
language without texts. **Section 9** describes four further variants, the *language packs*, which do
bring those texts from other builds: Русский, Türkçe and Polski, and the Español and Português of the Lumis
SX584-0204. The last of them, **v29**, is the universal image with every language found: twelve.

It also translates one row name. "Target RH (%)", a text written by the base package, was the same in the
seven languages; it now reads "HR cible (%)", "Ziel-rF (%)", "UR target (%)", "HR deseada (%)",
"UR alvo (%)" and "Doel-RV (%)". Every other text that the packages of this folder add already had its
seven translations (section 6).

There are three variants of the patch that opens the languages of the image (ASV line only). **They differ
in which languages are offered and in how the Language row is edited**:

| Folder | Input → output (files of `Fase1/Finais`, `Fase1/Finais/Novos`) | SHA-1 in → out | Languages | Language row |
|---|---|---|---|---|
| `.` | base → base + this patch: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401.bin` → `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-AllLanguages.bin` | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` → `290620af35544f5b361e8ac9d2d2291b24800da8` | all seven | opens the factory page, now with seven lines |
| `from_v29a/` | v29a → **v29_7**: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29a_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin` → `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29_7_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin` | `348b494187a66c66932bf8c52ec941d58fc4befd` → `73762180f9ee827376bf0e4fd287879d493f6a2b` | all seven | edited **in place**, like the factory EPR Level row: press the dial on the row, turn it to go through the seven languages, press again to store |
| `from_v29a_italiano/` | v29a → **v29i**: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29a_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin` → `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29i_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin` | `348b494187a66c66932bf8c52ec941d58fc4befd` → `fd3d0c649018175cbdd26d07ec24f73cca1498b3` | English, **Italiano**, Español, Português (Italiano in place of Français) | opens the factory page, with four lines as before |

The differences are forced by memory, not by taste (section 4): the image with every package of this
project has no room left for a longer Language page, and with one more line on that page the machine
does not start. So on that image there are two ways, and each is a variant:

- **v29_7** offers the seven languages and gives up the page: the Language setting is edited on its row.
- **v29i** keeps the menu exactly as the factory builds it, page included, and keeps four languages:
  Italiano takes the place of Français. No row, no page and no other language is lost or changed.

And there are four **language packs** (section 9), each a new file made from v29a, which change the set of
languages of the image itself:

| Folder | Output | SHA-1 out | Languages offered | Language row |
|---|---|---|---|---|
| `from_v29a_polski/` | **v29p** | `e26fbd34ad4d7c10ec493266c65a0690b0e36804` | English, Deutsch, **Türkçe**, **Polski** (the set of the Lumis SX584-0205) | the factory page, four lines |
| `from_v29a_fi/` | **v29fi** | `e82f365f2b6272f7017738ef49c56fc3ef576a33` | English, Français, Italiano, **Português of Portugal** (texts of the Lumis SX584-0204; the image also carries Deutsch and the Español of Spain, not offered: the page has four lines) | the factory page, four lines |
| `from_v29a_turkce_polski/` | **v29tp** | `7928bfcdd5ec161daa8a27a61dffc2136c9f0812` | the seven of v29_7 plus **Türkçe** and **Polski** | edited in place, as in v29_7 |
| `from_v29a_universal/` | **v29** (the universal image) | `918272b95ca41c63cba236c0d5aad76805453ab4` | **twelve**: the seven of v29_7, **Русский**, **Türkçe**, **Polski**, and the Español of Spain and the Português of Portugal (shown as "Español ES" and "Português PT") | edited in place, as in v29_7 |

The base image is the ASV output of the *Base iVAPS+AutoEPAP* package. **v29a** is the output of the
*HFT* package (`from_v27/`): v27 plus Mode HFT. It was called v29 until this package existed; the name v29
then went to the image with the seven languages edited in place, and the HFT-only image is kept under the label
v29a. On 2026-11-23 the names moved once more, at the owner's request: **v29 is now the universal image of
section 9.6** (twelve languages), and the image with the seven languages of the 0401, byte for byte the
former v29 (`73762180f9ee827376bf0e4fd287879d493f6a2b`), is kept as **v29_7**. The screenshots named `v29_*.png` are of that image.

Nothing else changes: no setting is written, the configuration of the machine is not modified, therapy
code is not touched, and the language chosen is stored by the factory code as before. The patch writes
nothing inside the area that airbreak-plus reserves for its own payloads (`0x080FCF98`–`0x080FFFFE`), nor
in the flash that the other packages of this folder use.

## 1. Contents of this folder

| Path | What it is |
|---|---|
| `patch.json` | The patch for the base image: 5 regions (184 bytes) with the bytes before and after |
| `apply_patch.py` | Applies or reverts the patch (Python 3 standard library only) |
| `payload/al_code.bin` | 32 bytes of code injected at `0x0803AF00` |
| `payload/al.lst`, `payload/al.sym` | Disassembly and symbol map of the payload |
| `src/all_languages.c` | Source of the payload (one source for both variants) |
| `src/build_payload.py`, `src/variants.json` | Rebuild the payload of each variant and compare it with `payload/` and `patch.json` |
| `tools/make_patch.py`, `tools/annotations.json` | Regenerate `patch.json` from the image pair |
| `tools/unit_test_languages.py` | Checks an image: static checks and the injected routines run in Unicorn (section 8.1) |
| `tools/check_stack.py` | Checks the patch against the packages it is stacked on (section 8.3) |
| `tools/unit_test_language_pack.py` | Checks an image of a language pack against the `texts.json` of its folder (section 9.4) |
| `screens/` | Emulator screenshots referred to in section 8.2 |
| `from_v29a/` | The variant for v29_7: `patch.json` (6 regions, 216 bytes), `apply_patch.py`, `payload/` (60 bytes), `tools/annotations.json` |
| `from_v29a_italiano/` | The variant for v29i: `patch.json` (5 regions, 184 bytes), `apply_patch.py`, `payload/` (32 bytes), `tools/annotations.json` |
| `from_v29a_polski/` | The language pack for v29p: `patch.json` (14 regions, 18004 bytes), `apply_patch.py`, `payload/` (32 bytes of code), `texts.json` (every text of every language and where it came from), `tools/annotations.json` |
| `from_v29a_fi/` | The language pack for v29fi: the same files (14 regions, 15656 bytes; 20 bytes of code) |
| `from_v29a_turkce_polski/` | The language pack for v29tp: the same files (15 regions, 23176 bytes; 60 bytes of code) |
| `from_v29a_universal/` | The language pack for v29, the universal image: the same files (15 regions, 40324 bytes; 60 bytes of code) |

## 2. Applying the patch

```
python apply_patch.py <input image> <output image>
python apply_patch.py --revert <patched image> <restored image>
python apply_patch.py --check <image>                 # says what the image is
python apply_patch.py --list                          # lists every region
python from_v29a/apply_patch.py <v29a image> <v29_7 image>
python from_v29a_italiano/apply_patch.py <v29a image> <v29i image>
python from_v29a_polski/apply_patch.py <v29a image> <v29p image>
python from_v29a_fi/apply_patch.py <v29a image> <v29fi image>
python from_v29a_turkce_polski/apply_patch.py <v29a image> <v29tp image>
python from_v29a_universal/apply_patch.py <v29a image> <v29 image>
```

`apply_patch.py` is strict: the input must have the SHA-1 written in `patch.json`, every region must hold
exactly the expected bytes, and the result must have the expected SHA-1; otherwise nothing is written.
Apply and revert were run on the seven variants (the four language packs included) and give back the
images of the tables byte for byte.

## 3. How the firmware limits the languages

Three things in the factory code decide what the Language setting shows (read in the disassembly of the
image; addresses are the same in both input images):

1. **The options.** Language is the setting with id `0x0212`, option variable number 5. The text of its
   option *n* is string 274 + *n*: 274 English, 275 Français, 276 Deutsch, 277 Italiano, 278 and 279
   Español, 280 and 281 Português, 282 Nederlands, 283 Svenska, and so on (21 options).
2. **Which options are offered.** For each option the menu asks the routine `0x0806A894` ("may this
   option be offered?"). For option variable 5 that routine reads **word variable 7**, a mask with one
   bit per language number that belongs to the configuration of the machine, and answers "no" when the
   bit of the option is clear:

   ```
   0806A8BC  ldrb  r0, [r4, #0x14]      ; which option variable
   0806A8BE  cmp   r0, #5               ; Language?
   0806A8C0  bne   0x0806A8D4
   0806A8C2  movs  r0, #7
   0806A8C4  bl    0x08066F9E           ; read word variable 7  <- the call this patch takes
   0806A8C8  movs  r1, #1
   0806A8CA  lsls  r1, r5               ; r5 = number of the option
   0806A8CC  tst   r0, r1
   0806A8CE  bne   0x0806A8D4           ; bit set: go on; clear: return 0
   ```

   This is the only place in the image where word variable 7 is read with `0x08066F9E` (the build checks
   it); step 4 reads it another way.
3. **Which texts are shown.** Every string record points to an array with one entry per language *of the
   image*. The column of the language in use is computed by `0x0806D160`: it counts, in a second mask
   (the languages of the image: the word at `0x080085F4`, value `0x1AF`, bits 0, 1, 2, 3, 5, 7 and 8),
   the bits below the number of the language in use. That works for any of the seven, allowed or not.

4. **Whether the choice stays.** A second factory routine (`0x080765B2`) checks the language in use
   against the same mask of word variable 7 and, when its bit is clear, puts the Language setting on the
   first language the mask allows. It reads the mask through the read method of an accessor it builds
   on its stack, not through `0x08066F9E`:

   ```
   080765E0  movs  r2, #0
   080765E2  movs  r1, #7
   080765E4  add   r0, sp, #0
   080765E6  bl    0x0806F4A8           ; build the accessor of word variable 7
   080765EA  bl    0x0806F4EE
   080765EE  ldr   r1, [sp]             ; its method table
   080765F0  add   r0, sp, #0
   080765F2  ldr   r1, [r1, #0x40]      ; \ the read method              <- the two instructions
   080765F4  blx   r1                   ; /                                  this patch takes
   080765F6  mov   r4, r0               ; the mask
   080765F8  movs  r5, #1
   080765FA  bl    0x08076792           ; number of the language in use
   080765FE  lsl.w r0, r5, r0
   08076602  tst   r4, r0
   08076604  bne   0x08076632           ; allowed: nothing to do
   ```

   Seen in the emulator with step 2 alone redirected: Deutsch could be picked, and the row read
   "English" again right after.

So the texts of Deutsch, Italiano and Nederlands are in the image and the text routines can show them;
steps 2 and 4 keep them out of the menu. A third routine builds the accessor of word variable 7
(`0x0806B158`); it tests the bits of languages 13, 16, 17 and 19 to pick a character set and is not
touched.

## 4. Why the Language row is edited in place in v29_7

The factory builds the whole menu when the machine starts, and every row and every line of a page is a
window taken from one pool (36,500 bytes; a window takes 52). The Language row opens a page with one
line for each language offered. The base image has 5,696 bytes of that pool free; v29a, with every
package of this project, has **28**.

With the hook of section 5.1 alone (the first one written), v29a did not start in the emulator: it stayed on the ResMed logo.
Read from the stack of that run: the window constructor `0x0806D2F8` asked for a window
(`0x08074198`), got none, and called the factory's fatal-error routine (`0x0806A364` with code `0x27`),
which ends in the endless loop at `0x080750D6`. Tried one language at a time (only Deutsch, only
Italiano, only Nederlands): the same stop each time. With the hook in place but the mask left as it was,
the machine started. So the stop is the pool running out, one window short.

The factory has a second style for a row of options, "in place" (the EPR Level row uses it): the row is
one window, there is no page, and the dial goes through the options on the row itself. The factory of
option rows (`0x08065D54`) picks it when option variable `0x4D` is 1:

```
08065D54  push  {r3, r4, r5, lr}
08065D56  mov   r4, r0               ; setting id
08065D58  mov   r5, r1
08065D5A  bl    0x08065DC6           ; "in place" style wanted?
08065D5E  cbz   r0, 0x08065D74
08065D60  movs  r0, #0x1c            ; in place: allocate 0x1C bytes ...
08065D62  bl    0x08063D5C
08065D66  cbz   r0, 0x08065D86
08065D68  mov   r2, r5
08065D6A  mov   r1, r4
08065D6C  pop.w {r3, r4, r5, lr}
08065D70  b.w   0x0806645C           ; ... and run the "in place" constructor
08065D74  movs  r0, #0x18            ; with a page: allocate 0x18 bytes ...
...
08065D84  b     0x08065C0E           ; ... and run the constructor of a row with a page
```

In the `from_v29a` variant the call that creates the Language row is redirected to `al_lang_row`, which
is that "in place" branch and nothing else. The Language page is then never built, which gives windows
back to the pool instead of taking more (measured in the emulator after start-up: 28 bytes and 3 window handles free in v29a, 392 bytes and 10 handles free in v29_7). Option variable `0x4D` is not touched, so every other
row keeps the style it had.

In the base variant the pool has room, the call is left alone and the row opens the factory page with
seven lines.

In the `from_v29a_italiano` variant the call is left alone too, and the page keeps the number of lines it
had: the mask loses the bit of Français and gains the bit of Italiano, so the page has English, Italiano,
Español and Português. The pool is as in v29a: 28 bytes and 3 handles free after start-up (measured).

## 5. What is changed: the regions

`apply_patch.py` also recomputes the two image checksums (`dbb8` → `8baa` and `54fa` → `4ba5` in the base variant; `339a` → `92c4` and `f739` → `e5e1` in
`from_v29a`; `339a` → `8c31` and `f739` → `e866` in `from_v29a_italiano`).

In every variant the two hooks of sections 5.1 and 5.2 change the mask in the same way,

```c
mask = (mask & ~LANG_CLEAR) | LANG_SET
```

with the two numbers given by the build:

| Variant | `LANG_SET` | `LANG_CLEAR` | Result on the emulated machine (mask `0xA3`) |
|---|---|---|---|
| `.` and `from_v29a` | `0x1AF` (the seven languages of the image) | `0` | `0x1AF`: English, Français, Deutsch, Italiano, Español, Português, Nederlands |
| `from_v29a_italiano` | `0x8` (Italiano) | `0x2` (Français) | `0xA9`: English, Italiano, Español, Português |

Base variant (5 regions, 184 bytes):

| Address | Bytes | Kind | Before → after | What |
|---|---|---|---|---|
| `0x08004818` | 8 | data | `0d00000090570108` → `0e00000040af0308` | String record 183 ("Target RH (%)", a row name of the base package that was the same text in the seven languages): longest text 13 -> 14, index array -> 0x0803AF40 |
| `0x0803AF00` | 32 | payload | erased (`FF`) → see below | Injected code (all_languages.c): al_lang_allowed and al_lang_mask, in factory-erased flash of the configuration block |
| `0x0803AF40` | 136 | data | erased (`FF`) → see below | Index array (one entry per language), seven raw string pointers and the texts of string 183 in the seven languages: "Target RH (%)", "HR cible (%)", "Ziel-rF (%)", "UR target (%)", "HR deseada (%)", "UR alvo (%)", "Doel-RV (%)" |
| `0x0806A8C4` | 4 | hook | `fcf76bfb` → `d0f71cfb` | Allowed options of the Language setting (inside the factory routine 0x0806A894): the call that reads the mask of the languages the machine configuration allows, bl 0x08066F9E -> bl al_lang_allowed (that mask, then OR 0x1AF: English, Francais, Deutsch, Italiano, Espanol, Portugues, Nederlands) |
| `0x080765F2` | 4 | hook | `096c8847` → `c4f78dfc` | Check of the language in use against the allowed languages (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 (the read method of the accessor of word variable 7) -> bl al_lang_mask (the same call; then OR 0x1AF: English, Francais, Deutsch, Italiano, Espanol, Portugues, Nederlands) |

Variant `from_v29a` (6 regions, 216 bytes):

| Address | Bytes | Kind | Before → after | What |
|---|---|---|---|---|
| `0x08004818` | 8 | data | `0d00000090570108` → `0e00000040af0308` | String record 183 ("Target RH (%)", a row name of the base package that was the same text in the seven languages): longest text 13 -> 14, index array -> 0x0803AF40 |
| `0x0803AF00` | 60 | payload | erased (`FF`) → see below | Injected code (all_languages.c): al_lang_allowed, al_lang_mask and al_lang_row, in factory-erased flash of the configuration block |
| `0x0803AF40` | 136 | data | erased (`FF`) → see below | Index array (one entry per language), seven raw string pointers and the texts of string 183 in the seven languages: "Target RH (%)", "HR cible (%)", "Ziel-rF (%)", "UR target (%)", "HR deseada (%)", "UR alvo (%)", "Doel-RV (%)" |
| `0x080627B2` | 4 | hook | `03f0cffa` → `d8f7b5fb` | Clinical Settings list: the call that creates the Language row, bl 0x08065D54 (factory of option rows) -> bl al_lang_row (the "in place" branch of that factory: the row takes one menu window instead of a page with one window per language) |
| `0x0806A8C4` | 4 | hook | `fcf76bfb` → `d0f71cfb` | Allowed options of the Language setting (inside the factory routine 0x0806A894): the call that reads the mask of the languages the machine configuration allows, bl 0x08066F9E -> bl al_lang_allowed (that mask, then OR 0x1AF: English, Francais, Deutsch, Italiano, Espanol, Portugues, Nederlands) |
| `0x080765F2` | 4 | hook | `096c8847` → `c4f78dfc` | Check of the language in use against the allowed languages (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 (the read method of the accessor of word variable 7) -> bl al_lang_mask (the same call; then OR 0x1AF: English, Francais, Deutsch, Italiano, Espanol, Portugues, Nederlands) |

Variant `from_v29a_italiano` (5 regions, 184 bytes):

| Address | Bytes | Kind | Before → after | What |
|---|---|---|---|---|
| `0x08004818` | 8 | data | `0d00000090570108` → `0e00000040af0308` | String record 183 ("Target RH (%)", a row name of the base package that was the same text in the seven languages): longest text 13 -> 14, index array -> 0x0803AF40 |
| `0x0803AF00` | 32 | payload | erased (`FF`) → see below | Injected code (all_languages.c): al_lang_allowed and al_lang_mask, in factory-erased flash of the configuration block |
| `0x0803AF40` | 136 | data | erased (`FF`) → see below | Index array (one entry per language), seven raw string pointers and the texts of string 183 in the seven languages: "Target RH (%)", "HR cible (%)", "Ziel-rF (%)", "UR target (%)", "HR deseada (%)", "UR alvo (%)", "Doel-RV (%)" |
| `0x0806A8C4` | 4 | hook | `fcf76bfb` → `d0f71cfb` | Allowed options of the Language setting (inside the factory routine 0x0806A894): the call that reads the mask of the languages the machine configuration allows, bl 0x08066F9E -> bl al_lang_allowed (that mask, then AND NOT 0x2 (Francais), OR 0x8 (Italiano)) |
| `0x080765F2` | 4 | hook | `096c8847` → `c4f78dfc` | Check of the language in use against the allowed languages (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 (the read method of the accessor of word variable 7) -> bl al_lang_mask (the same call; then AND NOT 0x2 (Francais), OR 0x8 (Italiano)) |

The area `0x0803AF00`–`0x0803AFFF` is erased flash (`0xFF`) in both input images, right below the area of
the HFT package (`0x0803B000`). The code starts at `0x0803AF00` and the strings at `0x0803AF40` in both
variants.

### 5.1 The hook on the allowed languages (`0x0806A8C4`, both variants)

`bl 0x08066F9E` becomes `bl 0x0803AF00` (`al_lang_allowed`). No other instruction of the factory routine
is changed, and the routine `0x08066F9E` itself is not touched.

```c
static u32 al_change(u32 mask)
{
	return (mask & ~(u32)LANG_CLEAR) | LANG_SET;
}

u32 al_lang_allowed(int index)
{
	return al_change(al_chain_lang(index));      /* al_chain_lang = 0x08066F9E */
}
```

It calls the reader the call held, with the argument it got, and changes the answer as the variant says.
In the variants that offer all seven, `LANG_SET` is computed by the build from the language list of the
input image. Bits the configuration allows beyond the ones named are passed on as they are.

### 5.2 The hook on the check of the language in use (`0x080765F2`, both variants)

The two instructions `ldr r1, [r1, #0x40]` and `blx r1` (4 bytes) become `bl al_lang_mask`. The routine
gets what those instructions had in the registers, the accessor in r0 and its method table in r1, makes
the same call and changes the answer in the same way:

```c
u32 al_lang_mask(void *accessor, void **method_table)
{
	return al_change(((al_read_fn)method_table[0x40 / 4])(accessor));
}
```

In the `from_v29a_italiano` variant this hook is also what takes Français away for good: a machine that
had Français stored finds its bit clear here and is put on the first language of the mask, English.

The second read of the mask in that routine (`0x0807661A`, in the loop that looks for the first allowed
language) is left as it is: it only runs when the language in use is not one of the seven and not
allowed by the configuration either.

### 5.3 The hook on the Language row (`0x080627B2`, `from_v29a` only)

```
080627AC  movs  r1, #0
080627AE  movw  r0, #0x212           ; Language
080627B2  bl    0x08065D54           ; factory of option rows  <- bl al_lang_row (0x0803AF10)
080627B6  movs  r1, r0
080627B8  movs  r0, r4
080627BA  bl    0x08064E8C           ; append the row to the Settings list
```

```c
void *al_lang_row(int var_id, int flag)
{
	void *item = fw_malloc(0x1C);                 /* 0x08063D5C */

	if (!item)
		return 0;
	return fw_inplace_ctor(item, var_id, flag);   /* 0x0806645C */
}
```

### 5.4 The injected code

Base variant, 32 bytes, SHA-1 `1ccfa2c7637c93fce2b4e2e02da2c5b7d7416465`:

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <al_lang_mask+0x2c08e>
 803af06:	f440 70d7 	orr.w	r0, r0, #430	@ 0x1ae
 803af0a:	f040 0001 	orr.w	r0, r0, #1
 803af0e:	bd08      	pop	{r3, pc}

0803af10 <al_lang_mask>:
 803af10:	b508      	push	{r3, lr}
 803af12:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af14:	4798      	blx	r3
 803af16:	f440 70d7 	orr.w	r0, r0, #430	@ 0x1ae
 803af1a:	f040 0001 	orr.w	r0, r0, #1
 803af1e:	bd08      	pop	{r3, pc}
```

Variant `from_v29a`, 60 bytes, SHA-1 `e013f5e622795f8f8043709b15b5555f792e4661`:

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <fw_inplace_ctor+0xb41>
 803af06:	f440 70d7 	orr.w	r0, r0, #430	@ 0x1ae
 803af0a:	f040 0001 	orr.w	r0, r0, #1
 803af0e:	bd08      	pop	{r3, pc}

0803af10 <al_lang_mask>:
 803af10:	b508      	push	{r3, lr}
 803af12:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af14:	4798      	blx	r3
 803af16:	f440 70d7 	orr.w	r0, r0, #430	@ 0x1ae
 803af1a:	f040 0001 	orr.w	r0, r0, #1
 803af1e:	bd08      	pop	{r3, pc}

0803af20 <al_lang_row>:
 803af20:	b538      	push	{r3, r4, r5, lr}
 803af22:	4604      	mov	r4, r0
 803af24:	201c      	movs	r0, #28
 803af26:	460d      	mov	r5, r1
 803af28:	f028 ff18 	bl	8063d5c <al_lang_row+0x28e3c>
 803af2c:	b128      	cbz	r0, 803af3a <al_lang_row+0x1a>
 803af2e:	462a      	mov	r2, r5
 803af30:	4621      	mov	r1, r4
 803af32:	e8bd 4038 	ldmia.w	sp!, {r3, r4, r5, lr}
 803af36:	f02b ba91 	b.w	806645c <fw_malloc+0x26ff>
 803af3a:	bd38      	pop	{r3, r4, r5, pc}
```

Variant `from_v29a_italiano`, 32 bytes, SHA-1 `0c67a6774b74c404d22b1a54d438773d58f43c66` (`bic.w r0, r0, #10` clears the bits of
Français and Italiano, `orr.w r0, r0, #8` sets Italiano again):

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <al_lang_mask+0x2c08e>
 803af06:	f020 000a 	bic.w	r0, r0, #10
 803af0a:	f040 0008 	orr.w	r0, r0, #8
 803af0e:	bd08      	pop	{r3, pc}

0803af10 <al_lang_mask>:
 803af10:	b508      	push	{r3, lr}
 803af12:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af14:	4798      	blx	r3
 803af16:	f020 000a 	bic.w	r0, r0, #10
 803af1a:	f040 0008 	orr.w	r0, r0, #8
 803af1e:	bd08      	pop	{r3, pc}
```

### 5.5 The translated row name (`0x0803AF40`–`0x0803AFC7` and the record at `0x08004818`)

String record 183 (at `0x08004260` + 8 × 183 = `0x08004818`) held the text "Target RH (%)" with every
language pointing to the same text. The record now points to a new index array at `0x0803AF40`; after it
come seven raw string pointers (at `0x0803AF50`, entries 27936 to 27942 of the raw string table
that starts at `0x0801FAD0`) and the seven texts. The first word of the record, the length of the longest
text, goes from 13 to 14.

## 6. The other texts of the packages, in the seven languages

Before choosing what to translate, every text that the packages of this folder add or replace was read
back from the v29a image in its seven columns and compared with the stock image: 12 factory records
replaced and 56 new records. Only "Target RH (%)" was missing translations. The names of modes and
functions are the same in every language on purpose (CPAP, AutoSet, APAP, APAP Löw, APAP F&P, PCV, HFT,
KPAP, SensAwake, softPAP, Auto EPAP); HFT follows the ResMed Lumis HFT, whose guide writes "HFT" in its
seven language sections.

The PCV, APAP F&P and HFT packages drew some values with a firmware routine that always returns the
English text; that was corrected in those packages on 2026-11-23 (their READMEs), before this one was
made.

## 7. Rebuilding

```
python src/build_payload.py          # needs arm-none-eabi-gcc on the PATH
```

compiles `src/all_languages.c` for each variant with the addresses and definitions of
`src/variants.json` and compares the result with `payload/al_code.bin` and with the hook regions of each
`patch.json`.

## 8. What was tested

### 8.1 `tools/unit_test_languages.py <image> [<input image> [set=0x..,clear=0x..]]`

The last argument tells the test which change of the mask to expect; without it, the one of the variants
that offer all seven. For v29i: `set=0x8,clear=0x2`. All checks pass on the three output images:

- the call at `0x0806A8C4` leads into the area of the package;
- string 183 reads back, through the image's own tables, as the seven texts above;
- the names of the seven languages are options 0, 1, 2, 3, 5, 7 and 8 of the Language setting;
- in Unicorn, with the factory reader replaced by a stub: stored mask `0xA3` → `0x1AF`, `0x00` → `0x1AF`,
  `0x1AF` → `0x1AF`, `0x10` → `0x1BF`, all bits set → all bits set (v29i: `0xA3` → `0xA9`, `0x00` → `0x08`,
  `0x1AF` → `0x1AD`, `0x10` → `0x18`); the reader is called once, with 7; the stack is balanced;
- `al_lang_mask`, in Unicorn, with an accessor and a method table made up in RAM: it calls the read
  method at offset `0x40` once, with the accessor, and returns its answer with the seven bits added;
- the Language row: in the base output and in v29i the factory call is untouched; in v29_7 the call leads to
  `al_lang_row`, which in Unicorn allocates `0x1C` bytes and runs the constructor `0x0806645C` with
  (block, `0x212`, 0), returns what it returns, and returns 0 without running it when there is no memory;
- against the input image: the only bytes that differ are in the package area, the hooks, the string
  record and the two checksums, and the package area was erased flash.

### 8.2 Machine emulator (the firmware booted, no window)

The output images were run in this project's emulator of the machine (STM32F407 core, display and front
panel; the firmware boots and the dial and keys are driven by a script; frames are saved at chosen
instruction counts). No CPU fault in any of the runs below.

**v29_7** (`73762180...`), Language row edited in place:

- The machine starts and reaches the Home screen like v29a.
- On the Language row, pressing the dial opens the edit on the row itself; each step of the dial shows
  the next language: English, Français, Deutsch, Italiano, Español, Português, Nederlands, and it stops
  there (`v29_language_row_edit_*.png`).
- Deutsch chosen and stored: the row reads "Sprache  Deutsch", the list title "Einstellungen"
  (`v29_deutsch_stored.png`). The same with Italiano ("Impostazioni", "Lingua  Italiano") and with
  Nederlands ("Instellingen", "Taal  Nederlands"). The choice stays: the lists below were walked after it.
- Lists read in the three new languages, each with the row names and values in that language:

  | Language | Mode HFT | Other lists walked |
  |---|---|---|
  | Deutsch | Modus HFT, Durchfluss 25, Zubehör, Schlauch, AB-Filter Nein, Ext. Befeuchter Nein, Ziel-rF (%) | PCV (Atemfrequenz, Tgl, Ziel-Vt Aus), APAP F&P (Max. Druck, Min. Druck, KPAP Aus, Komfort, SensAwake Ein, Rampe Aus, Startdruck) |
  | Italiano | Modal. HFT, Flusso 25, Accessori, Circuito, Filtro AB No, Umidif. esterno No, UR target (%) | iVAPS (Altezza, Tg freq paz, Target Va), APAP F&P (Pressione Max., Pressione Min., Maschera Oro-nasale, T. rampa, Pressione iniz.) |
  | Nederlands | Modus HFT, Flow 25, Accessoires, Slang, AB-Filter Nee, Ext. bevochtiger Nee, Doel-RV (%) | ASVAuto (Min EPAP, Max EPAP, Masker Volgelaat), PCV (Ademh.freq., Trigger Gem., Doel-Vt Uit) |

- The four languages the machine already offered still work through the same row: Français, Español and
  Português were chosen and stored in the same way, and "Target RH (%)" reads HR cible (%), HR deseada (%) and
  UR alvo (%) (`v29_francais_list_hft.png`, `v29_espanol_list_hft.png`, `v29_portugues_list_hft.png`).
- Menu-window pool after start-up: 28 bytes and 3 handles free in v29a; 392 bytes and 10 handles free
  in v29_7.

**v29i** (`fd3d0c64...`), Italiano in place of Français, factory page:

- The machine starts and reaches the Home screen.
- The Language page is the factory page with its four lines: Cancel, English, Italiano, Español,
  Português (`v29i_language_page.png`); the cursor stops on Português, the last line. Français is not
  on it.
- Italiano chosen on the page and stored: "Impostazioni", "Lingua  Italiano", "UR target (%)"
  (`v29i_italiano_stored.png`); the lists of Mode PCV (Modal. PCV, Freq. Resp., Trigger Media, Maschera
  Oro-nasale) and of Mode APAP F&P (Pressione Max., Pressione Min., T. rampa, Pressione iniz.) were
  walked in Italiano.
- Español and Português chosen and stored as before: "Modo HFT / Flujo 25 / HR deseada (%)" and
  "Modo HFT / Fluxo 25 / UR alvo (%)"; the Mode page ends with HFT in both.
- Menu-window pool after start-up: 28 bytes and 3 handles free, the same as v29a. No window was added
  or removed.

**Base + this patch** (`290620af...`), Language row with the factory page:

- The machine starts and reaches the Home screen.
- The Language page lists Cancel, English, Français, Deutsch, Italiano, Español, Português, Nederlands
  (`base_language_page_top.png`, `base_language_page_bottom.png`).
- Deutsch, Italiano and Nederlands were each chosen on the page and stored; the Settings list of Mode
  ASV was then walked in that language (`base_deutsch_list_asv.png`, `base_italiano_list_asv.png`,
  `base_nederlands_list_asv.png`), "Target RH (%)" reading Ziel-rF (%), UR target (%) and Doel-RV (%).
- Menu-window pool after start-up: 5,696 bytes and 112 handles free in the base image; 5,488 bytes and
  108 handles free with this patch (the page has more lines).

**What the emulator showed on the way** (these runs shaped the patch; they are not runs of the output
images):

- With the first hook alone, on v29a the machine stayed on the logo (section 4); the same hook with the
  mask unchanged started; with one language added, whichever, it did not.
- With the first hook alone, on the base image the page listed seven languages, but Deutsch chosen on
  it was undone at once: the row read "English" again. That is the routine of section 3, step 4, and
  the reason for the second hook.

### 8.3 `tools/check_stack.py`

Checks that no region of this patch touches a region of the packages it is stacked on, that no byte lies
in the airbreak-plus area or in the reserved ranges, that the code and the new strings only replace
erased flash, and that the hooks branch into the injected code. It passes on the seven variants (the language packs: sections 9.4 and 9.6); the shared
sites it lists are expected: the string record of "Target RH (%)", which the base package wrote.

### 8.4 Not proven

- **Anything on a device.** No image of this folder was written to a machine. In particular, what word
  variable 7 holds on a real machine was not read; the emulated machine allows English, Français, Español
  and Português.
- **The languages after a power cycle.** The language was chosen and the lists were read in the same run;
  a restart with Deutsch, Italiano or Nederlands stored was not run. The settings memory of the emulator
  starts from defaults in every run.
- **Every screen in the three new languages.** The Settings lists named above were read; the Home
  screen, the patient menus, the therapy screen, the alert windows and the Sleep Report in Deutsch,
  Italiano and Nederlands were not looked at. Their texts are factory texts of the image.
- **Fonts for every character.** The texts seen (ä, ü, ö in Deutsch among them) drew correctly; not
  every string of the three languages was drawn.
- **What leaves the machine.** Whether the data card, the modem or the reports record the language, and
  how software that reads them treats a language the configuration does not list, was not examined.
- **Français on v29i with Français stored.** That a machine which had Français stored comes up in English
  on v29i follows from the factory routine of section 3, step 4; it was not run (the emulator starts in
  English).
- **Other rows.** Only the Language row was changed to the "in place" style, and only in v29_7; the style
  of every other row is the one it had.

## 9. Language packs: v29p, v29fi, v29tp and the universal v29

Sections 3 to 8 are about the languages the image already has. The four variants of this section change
**which languages the image has**: they bring the text tables of languages the 0401 never had from two other
firmwares of the same platform, and rewrite the table that tells the firmware which language is in which
column. All four take the same input, **v29a** (`MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29a_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin`, SHA-1 `348b494187a66c66932bf8c52ec941d58fc4befd`), and each writes a new
file. Sections 9.1 to 9.5 describe the first three; the fourth, the universal **v29**, was made after them with
a better donor and has its own section, 9.6.

| Folder | Output | SHA-1 | Languages in the image | Languages offered | Language row |
|---|---|---|---|---|---|
| `from_v29a_polski/` | **v29p** | `e26fbd34ad4d7c10ec493266c65a0690b0e36804` | English, Deutsch, Türkçe, Polski (the set of the Lumis SX584-0205) | the same four | the factory page, four lines |
| `from_v29a_fi/` | **v29fi** | `e82f365f2b6272f7017738ef49c56fc3ef576a33` | English, Français, Deutsch, Italiano, Español (Spain), Português (Portugal) (the set of the Lumis SX584-0204 without Nederlands) | English, Français, Italiano, Português (Portugal) | the factory page, four lines |
| `from_v29a_turkce_polski/` | **v29tp** | `7928bfcdd5ec161daa8a27a61dffc2136c9f0812` | the seven of the 0401 plus Türkçe and Polski | all nine | edited in place, as in v29_7 |
| `from_v29a_universal/` | **v29** | `918272b95ca41c63cba236c0d5aad76805453ab4` | twelve (section 9.6) | all twelve | edited in place, as in v29_7 |

Output files (in `Fase1/Finais/Novos`): `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29p_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin`, and the same name with `v29fi` and `v29tp`.

Three things a reader should know before choosing one:

- **v29p has no Français, Italiano, Español, Português or Nederlands.** That is what "the language set of the
  0205" means. Their texts stay in the flash, but no record points to them any more.
- **v29fi offers four languages, not six.** The factory Language page of the image with every package of
  this project has room for four language lines and no more (section 4: 28 bytes of window memory are
  free, one more line needs 52). So neither six languages (with Deutsch) nor five (without it) fit on the
  page. The image carries the six columns; the four offered are a build constant (`offered` in
  `VARIANTS` of the generator, which becomes the two constants of the 20-byte payload). The choice of
  Português (Portugal) as the fourth, rather than Español (Spain) or Deutsch, was made by the author of this
  package, not asked for. Its Português is the one of Portugal ("Configurações", "Fuga", "Máscara Facial"),
  not the Brazilian one of the other images.
- **"English of England".** The English texts of the 0204 are the English texts of the 0401: pairing the
  records of the two by their Français, Deutsch, Italiano and Nederlands texts alone, 341 records pair and
  the English text is the same in all 341 (344 of 344 with the 0205, paired by Deutsch). There is nothing
  to bring; the English of the three variants is the English the image had.

### 9.1 How the firmware finds a text, and what the pack rewrites

1. A text is asked for by its number. The **string record** of text *n* is 8 bytes at
   `0x08004260 + 8·n`: the length of its longest version (u16), a zero (u16) and a pointer to its **index
   array**.
2. The index array has one u16 per language *of the image*. Each u16 is an index into the **raw string
   table** at `0x0801FAD0`, a table of 4-byte pointers to the zero-terminated UTF-8 texts.
3. Which entry of the index array belongs to a language is decided by the **language mask** at
   `0x080085F4` (a field of the descriptor of the Language setting): the column of language *k* is the
   number of set bits below bit *k*. In the 0401 the mask is `0x1AF` (languages 0, 1, 2, 3, 5, 7, 8), so
   Português (7) is column 5. The routine that returns the text in the language in use, `0x0806D09E`, takes
   the column from `0x0806D160`.

A language pack therefore writes, for a variant with *N* languages:

- **the texts the image did not have**, one after the other, in factory-erased flash from `0x08030000`,
  preceded by one raw pointer for each. The raw string table is indexed with a u16 from `0x0801FAD0`, so
  a pointer stored at `0x08030000` is entry 16,716 of that table, well inside the range of a u16;
- **a new index array for every string record**, with *N* entries in the order of the new mask: the
  entries of the languages the image already had are copied from the old array, the others point to the
  new raw pointers. A text identical to one the image already has reuses its entry;
- **the pointer of every string record**, to its new array, and the length field when a new text is
  longer than the old ones. The records are the 365 of the factory and the 56 that the packages of
  this project created for their own texts (found by walking the record table; they live in the areas of
  those packages, which is why `tools/check_stack.py` lists them as shared sites);
- **the language mask**: `0x1AF` → `0x48005` (v29p), `0x5F` (v29fi), `0x481AF` (v29tp).

The old index arrays (`0x08014510`–`0x08015BDF`) and every old text stay where they are, untouched and,
for the columns that were dropped, unreferenced.

The code is the same source as the rest of this package (`src/all_languages.c`, section 5): the two
readers of the mask of allowed languages return a constant set, the languages the variant offers
(`0x48005`, `0x4B`, `0x481AF`), whatever the configuration of the machine says; v29tp also
redirects the creation of the Language row to the "in place" style, for the reason of section 4. The
names on the Language page need nothing: the firmware already has the option texts of every language
number (Türkçe is option 15, Polski 18, the Español of Spain 4, the Português of Portugal 6).

The menu font was checked before anything else. The font of the menu texts (`GUI_FONT` at `0x08060DB4`,
22 pixels, 560 characters, a chain of ranges from the pointer at `+0x1C`) is byte for byte the font the
0204 and the 0205 use, and covers every character of the Turkish and Polish texts (ğ, ı, İ, ş, ç, ö, ü; ą,
ć, ę, ł, ń, ó, ś, ź, ż). The generator refuses to build if a new text has a character outside it.

### 9.2 Where every text comes from

The donors are the two factory images in `Binários Base` (read only, never modified):
`firmware-Lumis150_Stock_SX584-0205.bin` (English, Deutsch, Türkçe, Polski; 399 texts) and
`S10-Lumis-ST-A-SX584-0204.bin` (English, Français, Deutsch, Italiano, Español of Spain, Português of
Portugal, Nederlands; 399 texts).

The text numbers of the 0401 and of the SX584 firmwares **do not coincide**, so a text is never taken by
its number. A record of the 0401 is paired with a record of the donor through the texts both have in the
languages they share: (English, Deutsch) with the 0205, and (English, Français, Deutsch, Italiano,
Nederlands) with the 0204. When that key finds nothing, the English text alone is tried; when that finds
nothing either, the record has no counterpart. Each text of each variant is listed with its origin in
`texts.json` of the variant's folder. The origins:

| Origin in `texts.json` | Meaning |
|---|---|
| `image` | the text the input image already has in that language |
| `donor 0205`, `donor 0204` | the text of the donor record with the same texts in all the shared languages |
| `... (matched by the English text only)` | the donor record with the same English text; its other shared languages differ from the 0401's |
| `... (one of N)` | more than one donor record has that key and they do not all read the same; the record with the same number was preferred, else the first (3 texts in v29p and v29tp, 3 in v29fi) |
| `this project` | translated by the author of this package (table below); **not a ResMed text** |
| `no counterpart: English` | no donor record; the English text is kept (Türkçe, Polski) |
| `no counterpart: the Spanish / Portuguese text of the image` | no donor record; the Español or Português the image already had is kept (v29fi) |

v29p (1684 texts):

| Language | image | donor 0205 | donor 0205 (matched by the English text only) | this project | no counterpart: English |
|---|---|---|---|---|---|
| English (0) | 421 | — | — | — | — |
| Deutsch (2) | 420 | — | — | 1 | — |
| Türkçe (15) | — | 381 | 4 | 12 | 24 |
| Polski (18) | — | 381 | 4 | 12 | 24 |

v29fi (2526 texts):

| Language | image | donor 0204 | donor 0204 (matched by the English text only) | this project | no counterpart: the Spanish text of the image | no counterpart: the Portuguese text of the image |
|---|---|---|---|---|---|---|
| English (0) | 421 | — | — | — | — | — |
| Français (1) | 420 | — | — | 1 | — | — |
| Deutsch (2) | 420 | — | — | 1 | — | — |
| Italiano (3) | 420 | — | — | 1 | — | — |
| Español (4) | — | 378 | 7 | 1 | 35 | — |
| Português (6) | — | 378 | 7 | 3 | — | 33 |

v29tp (3789 texts):

| Language | image | donor 0205 | donor 0205 (matched by the English text only) | this project | no counterpart: English |
|---|---|---|---|---|---|
| English (0) | 421 | — | — | — | — |
| Français (1) | 420 | — | — | 1 | — |
| Deutsch (2) | 420 | — | — | 1 | — |
| Italiano (3) | 420 | — | — | 1 | — |
| Español (5) | 420 | — | — | 1 | — |
| Português (7) | 420 | — | — | 1 | — |
| Nederlands (8) | 420 | — | — | 1 | — |
| Türkçe (15) | — | 381 | 4 | 12 | 24 |
| Polski (18) | — | 381 | 4 | 12 | 24 |

**Kept in English in Türkçe and Polski** (24 records, some with the same text): KPAP, Humidifier tub/endcap Open, Tube Blocked, Tube Disconnected, Non Vented Mask, Low Min Ventilation, Apnoea Alarm, SpO2 Disconnected, Invalid SpO2 Data, APAP Löw, PCV, APAP F&P, HFT, SensAwake, dyn, std, softPAP, 1, 2, 3. They are the
names of modes and options that the packages of this project added and that are names in every language,
and the eight alarm names of records 355 to 364, which the 0401 has in English in all its seven
languages.

**Kept from the image in v29fi** (35 records in Español, 33 in Português): the same names
(KPAP, Humidifier tub/endcap Open, Tube Blocked, Tube Disconnected, Non Vented Mask, Low Min Ventilation, Apnoea Alarm, SpO2 Disconnected, Invalid SpO2 Data, APAP Löw, PCV, APAP F&P, HFT, SensAwake, dyn, std, softPAP, 1, 2, 3) and the texts of this project's packages, which the 0204 does not have and which keep the
translation those packages gave them: Auto Light → Luz auto, Col. Palette → Paleta cores, Blue → Azul, Pink → Rosa, Res Run Hours → Reset Hrs Func., Roof 12cmH₂O → Teto 12cmH₂O, Roof 12hPa → Teto 12hPa, Flow → Fluxo, softPAP Level → Nível softPAP (Português); Auto Light → Luz auto, Col. Palette → Paleta col., Blue → Azul, Pink → Rosa, Res Run Hours → Reinic. hs func, Roof 12cmH₂O → Techo 12cmH₂O, Roof 12hPa → Techo 12hPa, Flow → Flujo, Run Hours Reseted → Horas de funcionamiento restablecidas, softPAP Level → Nivel softPAP, Target Vt → Vc deseado (Español).

**Matched by the English text only** (worth a look by someone who reads the language):

| Record | English | Türkçe |
|---|---|---|
| 173 | Settings updated, press OK to continue | Ayarlar güncellendi, devam etmek için Tamam'a basın |
| 217 | No SpO2 data, check your oxi sensor attachment to module/finger | SpO2 verisi yok, oksi sensör modül/parmak bağlantınızı kontrol edin |
| 358 | High Leak | Yüksek Kaçak |
| 362 | Low SpO2 | Düşük SpO2 |

| Record | English | Polski |
|---|---|---|
| 173 | Settings updated, press OK to continue | Ustawienia zaktualizowane. Aby kontynuować, naciśnij OK |
| 217 | No SpO2 data, check your oxi sensor attachment to module/finger | Brak danych SpO2, sprawdź połączenie czujnika oksymetrycznego z modułem/palcem |
| 358 | High Leak | Duża nieszcz. |
| 362 | Low SpO2 | Nis. SpO2 |

| Record | English | Español (Spain) |
|---|---|---|
| 72 | Auto EPAP | EPAP automática |
| 173 | Settings updated, press OK to continue | Configuración actualizada: pulse Aceptar para continuar |
| 217 | No SpO2 data, check your oxi sensor attachment to module/finger | Sin datos de SpO2: revise ajuste/conexión del sensor |
| 220 | Non-vented mask detected, use vented mask or unblock your mask vents | Mascarilla sin ventil detectada, use masc con ventil o limpie orificios |
| 234 | Low SpO2 | SpO2 baja |
| 358 | High Leak | Fuga grave |
| 362 | Low SpO2 | SpO2 baja |

| Record | English | Português (Portugal) |
|---|---|---|
| 72 | Auto EPAP | Auto EPAP |
| 173 | Settings updated, press OK to continue | Configurações actualizadas; prima OK para continuar |
| 217 | No SpO2 data, check your oxi sensor attachment to module/finger | Sem dados SpO2; verifique ligação de sensor oxi ao módulo/dedo |
| 220 | Non-vented mask detected, use vented mask or unblock your mask vents | Másc. não vent, detectada; use másc. ventilada ou desobstrua a ventilação |
| 234 | Low SpO2 | SpO2 Baixa |
| 358 | High Leak | Fuga Alta |
| 362 | Low SpO2 | SpO2 Baixa |

**Translated in this project.** These are the texts of this project's own packages, which no ResMed
firmware has. The translations were written by the author of this package, by analogy with the factory
vocabulary of each language, and were **not reviewed by a native speaker**:

| English text | Русский | Türkçe | Polski | Português (Portugal) | Español (Spain) |
|---|---|---|---|---|---|
| Auto Light | Автоподсв. | Oto ışık | Auto światło | — | — |
| Blue | Синий | Mavi | Niebieski | — | — |
| Col. Palette | Палитра | Renk paleti | Paleta kolorów | — | — |
| Flow | Поток | Akış | Przepływ | — | — |
| Pink | Розовый | Pembe | Różowy | — | — |
| Res Run Hours | Сброс часов | Çal.saat sıfırla | Zeruj godz.pracy | — | — |
| Roof 12cmH₂O | Предел 12cmH₂O | Tavan 12cmH₂O | Pułap 12cmH₂O | — | — |
| Roof 12hPa | Предел 12hPa | Tavan 12hPa | Pułap 12hPa | — | — |
| Run Hours Reseted | Часы работы сброшены | Çalışma saatleri sıfırlandı | Godziny pracy wyzerowane | Horas de funcionamento a zero | — |
| softPAP Level | Уров. softPAP | softPAP düzeyi | Poziom softPAP | — | — |
| Target RH (%) | Задан. ОВ (%) | Hedef BN (%) | Docel.wilg. (%) | HR alvo (%) | HR deseada (%) |
| Target Vt | Задан. Vt | Hedef Vt | Docelowa Vt | Vc Alvo | — |

("Target RH (%)" also has the six translations of section 5.5 in the other languages, in all three
variants.)

### 9.3 The regions

`from_v29a_polski` (14 regions, 18004 bytes; code 32 bytes, SHA-1 `62584bddd7911752401f658ba6be2931e07f3099`;
tables `0x08030000`–`0x080338FF`, 14592 bytes; checksums `339a` → `bfca` and `f739` → `e866`):

| Address | Bytes | Kind | What |
|---|---|---|---|
| `0x08004260` | 2920 | data | The 365 factory string records: each now points to its new index array (and holds the length of its longest text) |
| `0x080085F4` | 4 | data | Languages of the image (the mask in the descriptor of the Language setting; it gives the text column of each language): 0x1AF -> 0x48005 (English, Deutsch, Türkçe, Polski) |
| `0x08030000` | 14592 | data | Language tables in factory-erased flash: 459 raw string pointers (0x08030000), the 459 texts the image did not have (0x0803072C), and 421 index arrays of 4 entries, one per string record (0x08032BD8) |
| `0x0803AF00` | 32 | payload | Injected code (all_languages.c): al_lang_allowed, al_lang_mask, in factory-erased flash of the configuration block |
| `0x0803B000` | 8 | data | String records 28084 to 28084, written by other packages of this project: each now points to its new index array |
| `0x0803B0A0` | 120 | data | String records 28104 to 28118, written by other packages of this project: each now points to its new index array |
| `0x0803BE00` | 8 | data | String records 28532 to 28532, written by other packages of this project: each now points to its new index array |
| `0x0803BF00` | 112 | data | String records 28564 to 28577, written by other packages of this project: each now points to its new index array |
| `0x0803D600` | 8 | data | String records 29300 to 29300, written by other packages of this project: each now points to its new index array |
| `0x0803D800` | 80 | data | String records 29364 to 29373, written by other packages of this project: each now points to its new index array |
| `0x0803DA10` | 8 | data | String records 29430 to 29430, written by other packages of this project: each now points to its new index array |
| `0x0803DB00` | 104 | data | String records 29460 to 29472, written by other packages of this project: each now points to its new index array |
| `0x0806A8C4` | 4 | hook | Allowed options of the Language setting (inside the factory routine 0x0806A894): bl 0x08066F9E -> bl al_lang_allowed (the mask becomes 0x48005: English, Deutsch, Türkçe, Polski) |
| `0x080765F2` | 4 | hook | Check of the language in use (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 -> bl al_lang_mask (the same mask) |

`from_v29a_fi` (14 regions, 15656 bytes; code 20 bytes, SHA-1 `6ce2140e1e4c3b502c786af8c865d3c8387f2833`;
tables `0x08030000`–`0x08032FDF`, 12256 bytes; checksums `339a` → `a739` and `f739` → `f7d4`):

| Address | Bytes | Kind | What |
|---|---|---|---|
| `0x08004260` | 2920 | data | The 365 factory string records: each now points to its new index array (and holds the length of its longest text) |
| `0x080085F4` | 4 | data | Languages of the image (the mask in the descriptor of the Language setting; it gives the text column of each language): 0x1AF -> 0x5F (English, Français, Deutsch, Italiano, Español, Português) |
| `0x08030000` | 12256 | data | Language tables in factory-erased flash: 195 raw string pointers (0x08030000), the 195 texts the image did not have (0x0803030C), and 421 index arrays of 6 entries, one per string record (0x08031C24) |
| `0x0803AF00` | 20 | payload | Injected code (all_languages.c): al_lang_allowed, al_lang_mask, in factory-erased flash of the configuration block |
| `0x0803B000` | 8 | data | String records 28084 to 28084, written by other packages of this project: each now points to its new index array |
| `0x0803B0A0` | 120 | data | String records 28104 to 28118, written by other packages of this project: each now points to its new index array |
| `0x0803BE00` | 8 | data | String records 28532 to 28532, written by other packages of this project: each now points to its new index array |
| `0x0803BF00` | 112 | data | String records 28564 to 28577, written by other packages of this project: each now points to its new index array |
| `0x0803D600` | 8 | data | String records 29300 to 29300, written by other packages of this project: each now points to its new index array |
| `0x0803D800` | 80 | data | String records 29364 to 29373, written by other packages of this project: each now points to its new index array |
| `0x0803DA10` | 8 | data | String records 29430 to 29430, written by other packages of this project: each now points to its new index array |
| `0x0803DB00` | 104 | data | String records 29460 to 29472, written by other packages of this project: each now points to its new index array |
| `0x0806A8C4` | 4 | hook | Allowed options of the Language setting (inside the factory routine 0x0806A894): bl 0x08066F9E -> bl al_lang_allowed (the mask becomes 0x4B: English, Français, Italiano, Português) |
| `0x080765F2` | 4 | hook | Check of the language in use (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 -> bl al_lang_mask (the same mask) |

`from_v29a_turkce_polski` (15 regions, 23176 bytes; code 60 bytes, SHA-1
`a5c0cfbd1934f9b0d88ad444ea9605507184be02`; tables `0x08030000`–`0x08034D13`, 19732 bytes; checksums `339a` → `7ac6` and `f739` → `e5e1`):

| Address | Bytes | Kind | What |
|---|---|---|---|
| `0x08004260` | 2920 | data | The 365 factory string records: each now points to its new index array (and holds the length of its longest text) |
| `0x080085F4` | 4 | data | Languages of the image (the mask in the descriptor of the Language setting; it gives the text column of each language): 0x1AF -> 0x481AF (English, Français, Deutsch, Italiano, Español, Português, Nederlands, Türkçe, Polski) |
| `0x08030000` | 19732 | data | Language tables in factory-erased flash: 464 raw string pointers (0x08030000), the 464 texts the image did not have (0x08030740), and 421 index arrays of 9 entries, one per string record (0x08032C30) |
| `0x0803AF00` | 60 | payload | Injected code (all_languages.c): al_lang_allowed, al_lang_mask and al_lang_row, in factory-erased flash of the configuration block |
| `0x0803B000` | 8 | data | String records 28084 to 28084, written by other packages of this project: each now points to its new index array |
| `0x0803B0A0` | 120 | data | String records 28104 to 28118, written by other packages of this project: each now points to its new index array |
| `0x0803BE00` | 8 | data | String records 28532 to 28532, written by other packages of this project: each now points to its new index array |
| `0x0803BF00` | 112 | data | String records 28564 to 28577, written by other packages of this project: each now points to its new index array |
| `0x0803D600` | 8 | data | String records 29300 to 29300, written by other packages of this project: each now points to its new index array |
| `0x0803D800` | 80 | data | String records 29364 to 29373, written by other packages of this project: each now points to its new index array |
| `0x0803DA10` | 8 | data | String records 29430 to 29430, written by other packages of this project: each now points to its new index array |
| `0x0803DB00` | 104 | data | String records 29460 to 29472, written by other packages of this project: each now points to its new index array |
| `0x080627B2` | 4 | hook | Clinical Settings list: the call that creates the Language row, bl 0x08065D54 -> bl al_lang_row (the "in place" branch of that factory) |
| `0x0806A8C4` | 4 | hook | Allowed options of the Language setting (inside the factory routine 0x0806A894): bl 0x08066F9E -> bl al_lang_allowed (the mask becomes 0x481AF: English, Français, Deutsch, Italiano, Español, Português, Nederlands, Türkçe, Polski) |
| `0x080765F2` | 4 | hook | Check of the language in use (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 -> bl al_lang_mask (the same mask) |

The bytes of each region, before and after, are in the `patch.json` of the folder. The tables use the
factory-erased flash `0x08030000`–`0x0803AEFF` (44,800 bytes, erased in v29a; no package of this project
uses it); the largest variant, v29tp, leaves 25068 bytes of it free. The code is at `0x0803AF00`,
as in the other variants. Nothing is written in the airbreak-plus area or in the reserved ranges.

`src/build_payload.py` rebuilds the code of these variants, not their tables. The tables are complete in
each `patch.json`; they were produced by this project's generator (`Fase1/findings/prova_fp/build_lp.py`,
which needs the project's own modules and the two donor images and is not part of this folder).
`texts.json` and section 9.1 are enough to check them without it, and that is what the unit test of
section 9.4 does.

The injected code of the three (the two readers return a constant: `bic` clears every bit, `orr` or `movw`
/ `movt` sets the languages offered):

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <al_lang_mask+0x2c08e>
 803af06:	4801      	ldr	r0, [pc, #4]	@ (803af0c <al_lang_allowed+0xc>)
 803af08:	bd08      	pop	{r3, pc}
 803af0a:	bf00      	nop
 803af0c:	00048005 	.word	0x00048005

0803af10 <al_lang_mask>:
 803af10:	b508      	push	{r3, lr}
 803af12:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af14:	4798      	blx	r3
 803af16:	4801      	ldr	r0, [pc, #4]	@ (803af1c <al_lang_mask+0xc>)
 803af18:	bd08      	pop	{r3, pc}
 803af1a:	bf00      	nop
 803af1c:	00048005 	.word	0x00048005
```

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <al_lang_mask+0x2c094>
 803af06:	204b      	movs	r0, #75	@ 0x4b
 803af08:	bd08      	pop	{r3, pc}

0803af0a <al_lang_mask>:
 803af0a:	b508      	push	{r3, lr}
 803af0c:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af0e:	4798      	blx	r3
 803af10:	204b      	movs	r0, #75	@ 0x4b
 803af12:	bd08      	pop	{r3, pc}
```

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <fw_inplace_ctor+0xb41>
 803af06:	4801      	ldr	r0, [pc, #4]	@ (803af0c <al_lang_allowed+0xc>)
 803af08:	bd08      	pop	{r3, pc}
 803af0a:	bf00      	nop
 803af0c:	000481af 	.word	0x000481af

0803af10 <al_lang_mask>:
 803af10:	b508      	push	{r3, lr}
 803af12:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af14:	4798      	blx	r3
 803af16:	4801      	ldr	r0, [pc, #4]	@ (803af1c <al_lang_mask+0xc>)
 803af18:	bd08      	pop	{r3, pc}
 803af1a:	bf00      	nop
 803af1c:	000481af 	.word	0x000481af

0803af20 <al_lang_row>:
 803af20:	b538      	push	{r3, r4, r5, lr}
 803af22:	4604      	mov	r4, r0
 803af24:	201c      	movs	r0, #28
 803af26:	460d      	mov	r5, r1
 803af28:	f028 ff18 	bl	8063d5c <al_lang_row+0x28e3c>
 803af2c:	b128      	cbz	r0, 803af3a <al_lang_row+0x1a>
 803af2e:	462a      	mov	r2, r5
 803af30:	4621      	mov	r1, r4
 803af32:	e8bd 4038 	ldmia.w	sp!, {r3, r4, r5, lr}
 803af36:	f02b ba91 	b.w	806645c <fw_malloc+0x26ff>
 803af3a:	bd38      	pop	{r3, r4, r5, pc}
```

### 9.4 What was tested

**`tools/unit_test_language_pack.py <image> <texts.json> <patch.json> [<input image>]`**, all checks pass on
the three output images:

- the mask at `0x080085F4` is the set of languages of `texts.json`;
- every text of `texts.json` (1684, 2526 and 3789 texts) is read back from the
  image the way the firmware reads it (record → index array → raw pointer → text, column by the mask) and
  is the text listed;
- the option texts of the Language setting for the language numbers of the variant are its language
  names;
- every character of every text the input image did not have is in the menu font;
- in Unicorn, the two injected readers return the set offered whatever the factory code would have read
  (`0xA3`, `0`, `0x1AF`, all bits), calling the factory reader once, with the stack balanced; the Language
  row is the factory call in v29p and v29fi and the "in place" routine of section 5.3 in v29tp;
- against v29a: every byte that differs is inside a region of `patch.json` or one of the two checksums
  (15,917, 13,534 and 21,085 bytes), and the code and the tables only replace erased flash.

`apply_patch.py` and `--revert` give back the images byte for byte; `src/build_payload.py` rebuilds the
three payloads identical; `tools/check_stack.py` passes with the seven variants (the shared sites it lists
for these three are the string records, which other packages created and this one repoints).

**Machine emulator** (the firmware booted, no window):

The three images were run in this project's emulator of the machine, in the same way as in section 8.2
(the dial and keys driven by a script, frames saved at chosen instruction counts). The images run were
the ones of the build's test stage, which are byte for byte the output images (same SHA-1). No CPU fault
in any run, and all three start and reach the Home screen.

**v29p** (`e26fbd34...`):

- The Language page is the factory page: Cancel, English, Deutsch, Türkçe, Polski
  (`v29p_language_page.png`); the cursor stops on Polski (`v29p_language_page_last_line.png`).
- Türkçe chosen and stored: list title "Ayarlar", "Dil  Türkçe", "Hedef BN (%)  85", Seçenekler, "Temel
  Açık", "Sızıntı Uyarısı  Kplı", "SmartStart  Kplı", Konfigürasyon (`v29p_turkce_stored.png`). The choice
  stays: the lists below were walked after it.
- Polski chosen and stored: "Ustawienia", "Język  Polski", "Docel.wilg. (%)  85", Opcje, "Podstawowe  Wł.",
  "Al. nieszcz.  Wył.", Konfiguracja (`v29p_polski_stored.png`).
- Lists read, every letter drawn (ğ, ı, ş, ç, ü, ö; ę, ł, ś, ż, ń, ą):

  | Language | Mode HFT | Mode PCV | Mode APAP F&P |
  |---|---|---|---|
  | Türkçe | Mod HFT, Akış 25, Aksesuarlar, Hortum SlimLine, AB Filtresi Hayır, Har. Nemlndirici Hayır, Hedef BN (%) 85 | Mod PCV, IPAP, EPAP, Solunum Hızı 10.0, Ti 2.0sn, Tetik Orta, Hedef Vt Kplı, Maske Tam Yüz, Konfor | Mod APAP F&P, Azami Basınç 20.0, Min Basınç 4.0, KPAP Kplı, Maske Tam Yüz, Konfor, SensAwake Açık, Rampa Zmn Kplı, Basıncı Başlat 4.0, EPR Kplı |
  | Polski | Tryb HFT, Przepływ 25, Akcesoria, Rura SlimLine, Filtr AB Nie, Zew. nawilżacz Nie, Docel.wilg. (%) 85 | Tryb PCV, IPAP, EPAP, Częst. oddechu 10.0, Ti 2.0s, Wyzwalacz Średni, Docelowa Vt Wył., Maska Pełnotwarz., Komfort | Tryb APAP F&P, Ciśn. maks. 20.0, Ciśn. min. 4.0, KPAP Wył., Maska Pełnotwarz., Komfort, SensAwake Wł., Czas naras. Wył., Ciśn. pocz. 4.0, EPR Wył. |

- The Mode page, opened in both languages, keeps its 13 options, HFT last and selected.
- Menu-window pool after start-up: 28 bytes and 3 handles free, the same as v29a. No window was added
  or removed.

**v29fi** (`e82f365f...`):

- The Language page is the factory page: Cancel, English, Français, Italiano, Português
  (`v29fi_language_page.png`); the cursor stops on Português.
- Português chosen and stored: "Configurações", "Idioma  Português", "HR alvo (%)  85", Opções, "Acesso  Lig",
  "Alerta Fuga  Desl", "SmartStart  Desl", Configuração (`v29fi_portugues_stored.png`). These are the texts
  of the Portuguese of Portugal of the 0204 (v29a reads "Configs" and "UR alvo (%)").
- Lists read in that Português: Mode HFT (Modo HFT, Fluxo 25, Acessórios, Tubo SlimLine, Filtro AB Não,
  Humid. Externo Não), Mode PCV (IPAP, EPAP, Freq Resp 10.0, Ti 2.0s, Trigger Méd, Vc Alvo Desl, Máscara
  Facial, Conforto), Mode APAP F&P (Pressão Máx 20.0, Pressão Mín 4.0, KPAP Desl, Máscara Facial, Conforto,
  SensAwake Lig, Tempo rampa Desl, Pressão Inicial 4.0). The Mode page keeps its 13 options.
- Italiano chosen and stored: "Impostazioni", "Lingua  Italiano", "UR target (%)  85"
  (`v29fi_italiano_stored.png`); the list of Mode iVAPS was walked in Italiano (Altezza, Tg freq paz,
  Target Va, Auto EPAP, PS Min., PS Max., Ti Max, Ti Min). These are the texts v29a already had.
- Menu-window pool after start-up: 28 bytes and 3 handles free, the same as v29a.

**v29tp** (`7928bfcd...`):

- On the Language row, pressing the dial opens the edit on the row itself; each step of the dial shows
  the next language: English, Français, Deutsch, Italiano, Español, Português, Nederlands, Türkçe, Polski,
  and it stops there (`v29tp_language_row_edit_turkce.png`, `v29tp_language_row_edit_polski.png`).
- Türkçe chosen and stored ("Ayarlar", "Dil  Türkçe"); lists of Mode HFT and Mode PCV as in v29p, and the
  list of Mode iVAPS (Mod iVAPS, Boy 70inç, Hedef Slnm Hızı 15, Hedef Va 5.2L/dk, Oto EPAP Kplı, EPAP, Min
  BD, Azami BD, Max Ti 2.0sn, Min Ti, Yükslm Süre, Tetik Orta, Döngü Orta, Maske Tam Yüz).
- Polski chosen and stored ("Ustawienia", "Język  Polski"); lists of Mode APAP F&P as in v29p and of Mode
  ASVAuto (Tryb ASVAuto, Min. EPAP 4.0, Maks. EPAP 15.0, Min. PS 3.0, Maks. PS 15.0, Maska Pełnotwarz.,
  Komfort, Czas naras., Akcesoria, Rura SlimLine, Filtr AB Nie, Zew. nawilżacz Nie).
- Menu-window pool after start-up: 392 bytes and 10 handles free, the same as v29_7 (the Language page is
  not built).

### 9.5 Not proven

- **Anything on a device.** None of the three images was written to a machine.
- **The translations.** The texts taken from the donors are texts of ResMed firmwares, but the pairing of
  a 0401 record with a donor record is by text, not by meaning: a record whose English and Deutsch (and,
  for the 0204, Français, Italiano and Nederlands) texts equal those of a donor record is assumed to be
  the same text. The texts matched by the English alone and the translations made in this project are
  listed in section 9.2 so that they can be read by someone who speaks the language; nobody did.
- **Every screen.** The Settings lists named above were read. The Home screen, the patient menus, the
  therapy screen, the alert windows, the Sleep Report and the long messages in Türkçe, Polski and the
  Español and Português of the 0204 were not looked at; that their texts are in the image as listed is
  what the unit test shows, not that each fits its place on the screen.
- **Texts longer than their place.** A new text can be longer than every text the record had (the length
  field of the record was raised when so). Whether every window that shows such a text has room for it
  was not examined beyond the lists read.
- **The languages not chosen in the emulator.** Deutsch in v29p, Français in v29fi, and the seven older
  languages in v29tp were not chosen in a run of these images; their columns are copies of the entries
  the image had (checked text by text by the unit test), and they were seen working in v29_7 and v29i.
- **Español (Spain) and Deutsch in v29fi.** Their columns are in the image but the setting does not offer
  them, so nothing shows them.
- **A machine that has another language stored.** v29p has no Français, Español, Português, Italiano or
  Nederlands, and v29fi has neither the Español and Português of the other numbers (5 and 7) nor
  Nederlands. That a machine with one of those stored comes up in the first language allowed (English)
  follows from the factory routine of section 3, step 4; it was not run. The emulator starts in English.
- **The languages after a power cycle**, **the alarm names** (kept in English, as the 0401 has them in
  every language) and **what leaves the machine** (data card, modem, reports), as in section 8.4.

### 9.6 The universal image: v29, twelve languages

`from_v29a_universal/` makes **v29** from v29a: every language for which texts were found, twelve in all,
with the Language setting edited in place on its row (the style of v29_7 and v29tp; section 4).

| Number | Language | Name on the row | Texts from |
|---|---|---|---|
| 0 | English | English | the image |
| 1 | Français | Français | the image |
| 2 | Deutsch | Deutsch | the image |
| 3 | Italiano | Italiano | the image |
| 4 | Español of Spain | **Español ES** | the Lumis SX584-0204 |
| 5 | Español (the one of the 0401) | Español | the image |
| 6 | Português of Portugal | **Português PT** | the Lumis SX584-0204 |
| 7 | Português (the one of the 0401, Brazilian) | Português | the image |
| 8 | Nederlands | Nederlands | the image |
| 14 | Русский | Русский | the other build of the SX567-0401 |
| 15 | Türkçe | Türkçe | the other build of the SX567-0401 |
| 18 | Polski | Polski | the other build of the SX567-0401 |

Output: `MOD-S10-ASV-safev2-permode-ramp-iVAPS-Id-AutoEPAP-SX567-0401-ordem_ComoQuero_v29_Altura2_Agrupado_BlocoSel_Formato_PreviaAoVivo_LearnTargets_Roof12_ColPalette_PermodeLive_RampAuto_AutoLight_KPAP.bin`, SHA-1 `918272b95ca41c63cba236c0d5aad76805453ab4` (input v29a, `348b494187a66c66932bf8c52ec941d58fc4befd`). The file that had this name
before, with the seven languages, is kept unchanged under the label **v29_7**.

**No other language was found.** The Language setting has names for more (Svenska, Dansk, Norsk, Suomi,
Česky, 日本語, 中文), but no image available to this project has their texts, and the 22-pixel menu font
has no Japanese or Chinese characters. The images searched are the factory images of this project
(SX567-0401, 0305 and 0306; SX584-0202, 0204 and 0205) and the 1 MiB images of the other firmware folders
of the same computer (among them an SX567-0302 and the second 0401 build described next).

#### A third donor: the other build of the same firmware

The search for more languages found a second factory image of the **SX567-0401** itself: build 37113
(the image this project works on is build 37092), SHA-1 `902fff87511e005100029d2059d680d325464ee6`, file
`asv_firmware-aircurve-37113-SX567-0401.bin`. It is **not inside this project's folders** (it sits in the
`firmware` folder of the emulator, `ResMedS10Emulator`), was only read, and the generator checks its
SHA-1 before using it. Its languages are English, Français, Deutsch, Nederlands, **Русский**, Türkçe and
Polski.

Compared with the stock image of this project:

- the application (`0x08040000` onwards) is the same code and the same fonts: one byte differs
  (`0x08066470`, the constant that the constructor of the "in place" row class stores at `+0x18`:
  `movs r0, #1` in this project's stock image, `movs r0, #0` in build 37113), plus the checksum;
- the configuration block differs in 43,986 bytes: the text tables and the language mask;
- **the text numbers are the same**: in all 365 records, the English, Français, Deutsch and Nederlands
  texts of the two builds are identical. So, unlike the SX584 donors, a text of this donor is taken
  from the record with the same number, with no pairing by content.

This also **checks the pairing of sections 9.1 to 9.5**. Of the 730 Türkçe and Polski texts that v29tp
took from the Lumis 0205 by pairing, 699 are byte for byte the texts of build 37113 at the same number.
The other 31 are: the 12 records that the packages of this project gave a new meaning (their texts in
build 37113 are those of the old meaning, so the pairing or the translation of section 9.2 is the
right one there), three texts that differ only by a space at the end, and two alarm names ("High
Leak", "Low SpO2") that the 0205 translates and the 0401 keeps in English. v29p and v29tp were left as
delivered; v29 uses build 37113.

#### Where every text of v29 comes from

For Русский, Türkçe and Polski, in this order: the translation made in this project when the text
belongs to one of its packages; the record with the same number in build 37113, when its English,
Français, Deutsch and Nederlands texts are those of the image (the record was not given a new meaning);
another record of build 37113 with those same four texts; for Türkçe and Polski, the pairing with the
0205 of section 9.2; a record of build 37113 with the same English text; and, failing all, the English
text. Español ES and Português PT come from the 0204 exactly as in v29fi (section 9.2).

| Language | image | donor 0401 build 37113 | donor 0401 build 37113 (same texts, another record) | donor 0205 | donor 0204 | donor 0204 (matched by the English text only) | this project | this project (language name) | no counterpart: English | no counterpart: the Spanish text of the image | no counterpart: the Portuguese text of the image |
|---|---|---|---|---|---|---|---|---|---|---|---|
| English (0) | 419 | — | — | — | — | — | — | 2 | — | — | — |
| Français (1) | 418 | — | — | — | — | — | 1 | 2 | — | — | — |
| Deutsch (2) | 418 | — | — | — | — | — | 1 | 2 | — | — | — |
| Italiano (3) | 418 | — | — | — | — | — | 1 | 2 | — | — | — |
| Español ES (4) | — | — | — | — | 376 | 7 | 1 | 2 | — | 35 | — |
| Español (5) | 418 | — | — | — | — | — | 1 | 2 | — | — | — |
| Português PT (6) | — | — | — | — | 376 | 7 | 3 | 2 | — | — | 33 |
| Português (7) | 418 | — | — | — | — | — | 1 | 2 | — | — | — |
| Nederlands (8) | 418 | — | — | — | — | — | 1 | 2 | — | — | — |
| Русский (14) | — | 351 | 39 | — | — | — | 12 | 2 | 17 | — | — |
| Türkçe (15) | — | 351 | 39 | 1 | — | — | 12 | 2 | 16 | — | — |
| Polski (18) | — | 351 | 39 | 1 | — | — | 12 | 2 | 16 | — | — |

(5052 texts; "another record": 39 per language, the names of the modes and On / Off, which
the packages placed in new records.)

- **Kept in English in Русский** (17 records): Auto EPAP, KPAP, APAP Löw, PCV, APAP F&P, HFT, SensAwake, dyn, std, softPAP, 1, 2, 3. In Türkçe and Polski: KPAP, APAP Löw, PCV, APAP F&P, HFT, SensAwake, dyn, std, softPAP, 1, 2, 3.
- **From the 0205 in v29:** record 72 "Auto EPAP": Oto EPAP (Türkçe), and the same record in Polski.
- **The two language names.** The firmware calls both languages 4 and 5 "Español" and both 6 and 7
  "Português", because no factory image has the two of a pair. With both offered on the same row they
  could not be told apart, so the option texts of languages 4 and 6 (string records 278 and 280) were
  changed to "Español ES" and "Português PT". These two names are this project's, not ResMed's. The
  names of languages 5 and 7 are untouched.
- **Translated in this project** (not ResMed texts, not reviewed by a native speaker): the table of
  section 9.2, which includes the Русский column of this variant.

#### Regions

`from_v29a_universal` (15 regions, 40324 bytes; code 60 bytes, SHA-1 `d32000d097d86d667419dee851cf434744b96af6`;
tables `0x08024000`–`0x0802D00F`, 36880 bytes; checksums `339a` → `2e94` and `f739` → `e5e1`):

| Address | Bytes | Kind | What |
|---|---|---|---|
| `0x08004260` | 2920 | data | The 365 factory string records: each now points to its new index array (and holds the length of its longest text) |
| `0x080085F4` | 4 | data | Languages of the image (the mask in the descriptor of the Language setting; it gives the text column of each language): 0x1AF -> 0x4C1FF (English, Français, Deutsch, Italiano, Español ES, Español, Português PT, Português, Nederlands, Русский, Türkçe, Polski) |
| `0x08024000` | 36880 | data | Language tables in factory-erased flash: 900 raw string pointers (0x08024000), the 900 texts the image did not have (0x08024E10), and 421 index arrays of 12 entries, one per string record (0x0802A898) |
| `0x0803AF00` | 60 | payload | Injected code (all_languages.c): al_lang_allowed, al_lang_mask and al_lang_row, in factory-erased flash of the configuration block |
| `0x0803B000` | 8 | data | String records 28084 to 28084, written by other packages of this project: each now points to its new index array |
| `0x0803B0A0` | 120 | data | String records 28104 to 28118, written by other packages of this project: each now points to its new index array |
| `0x0803BE00` | 8 | data | String records 28532 to 28532, written by other packages of this project: each now points to its new index array |
| `0x0803BF00` | 112 | data | String records 28564 to 28577, written by other packages of this project: each now points to its new index array |
| `0x0803D600` | 8 | data | String records 29300 to 29300, written by other packages of this project: each now points to its new index array |
| `0x0803D800` | 80 | data | String records 29364 to 29373, written by other packages of this project: each now points to its new index array |
| `0x0803DA10` | 8 | data | String records 29430 to 29430, written by other packages of this project: each now points to its new index array |
| `0x0803DB00` | 104 | data | String records 29460 to 29472, written by other packages of this project: each now points to its new index array |
| `0x080627B2` | 4 | hook | Clinical Settings list: the call that creates the Language row, bl 0x08065D54 -> bl al_lang_row (the "in place" branch of that factory) |
| `0x0806A8C4` | 4 | hook | Allowed options of the Language setting (inside the factory routine 0x0806A894): bl 0x08066F9E -> bl al_lang_allowed (the mask becomes 0x4C1FF: English, Français, Deutsch, Italiano, Español ES, Español, Português PT, Português, Nederlands, Русский, Türkçe, Polski) |
| `0x080765F2` | 4 | hook | Check of the language in use (inside the factory routine 0x080765B2): ldr r1, [r1, #0x40] ; blx r1 -> bl al_lang_mask (the same mask) |

The tables of this variant start at `0x08024000`, lower than those of the other three, because twelve
languages do not fit from `0x08030000`. The flash from `0x080222BC` to `0x0803AFFF` is erased in v29a
and no package of this project uses it below `0x0803AF00`; 57,072 bytes stay free after the tables.
The mask of the image and the set offered are both `0x4C1FF`.

```
0803af00 <al_lang_allowed>:
 803af00:	b508      	push	{r3, lr}
 803af02:	f02c f84c 	bl	8066f9e <fw_inplace_ctor+0xb41>
 803af06:	4801      	ldr	r0, [pc, #4]	@ (803af0c <al_lang_allowed+0xc>)
 803af08:	bd08      	pop	{r3, pc}
 803af0a:	bf00      	nop
 803af0c:	0004c1ff 	.word	0x0004c1ff

0803af10 <al_lang_mask>:
 803af10:	b508      	push	{r3, lr}
 803af12:	6c0b      	ldr	r3, [r1, #64]	@ 0x40
 803af14:	4798      	blx	r3
 803af16:	4801      	ldr	r0, [pc, #4]	@ (803af1c <al_lang_mask+0xc>)
 803af18:	bd08      	pop	{r3, pc}
 803af1a:	bf00      	nop
 803af1c:	0004c1ff 	.word	0x0004c1ff

0803af20 <al_lang_row>:
 803af20:	b538      	push	{r3, r4, r5, lr}
 803af22:	4604      	mov	r4, r0
 803af24:	201c      	movs	r0, #28
 803af26:	460d      	mov	r5, r1
 803af28:	f028 ff18 	bl	8063d5c <al_lang_row+0x28e3c>
 803af2c:	b128      	cbz	r0, 803af3a <al_lang_row+0x1a>
 803af2e:	462a      	mov	r2, r5
 803af30:	4621      	mov	r1, r4
 803af32:	e8bd 4038 	ldmia.w	sp!, {r3, r4, r5, lr}
 803af36:	f02b ba91 	b.w	806645c <fw_malloc+0x26ff>
 803af3a:	bd38      	pop	{r3, r4, r5, pc}
```

#### What was tested

`tools/unit_test_language_pack.py` passes on the output image: 5052 texts read back through the
tables of the image as listed in `from_v29a_universal/texts.json`; the twelve names; every character of
every new text in the menu font (the Cyrillic alphabet А–я is in it); the two readers return
`0x4C1FF`; the Language row is the "in place" routine; every byte that differs from v29a is inside a
region or a checksum, and the code and the tables only replace erased flash. Apply and revert give
back the images; `src/build_payload.py` rebuilds the code identical; `tools/check_stack.py` passes.

**Machine emulator** (the firmware booted, no window; the image run is the one of the build's test stage,
byte for byte the output image, SHA-1 `918272b9...`). No CPU fault in any of the ten runs; the machine
starts and reaches the Home screen.

- On the Language row, pressing the dial opens the edit on the row itself; each step of the dial shows
  the next language: English, Français, Deutsch, Italiano, Español ES, Español, Português PT, Português,
  Nederlands, Русский, Türkçe, Polski, and it stops there (`v29universal_language_row_edit_*.png`).
  While "Português PT" is being edited with the menu in English, its box covers the last letter of the
  word "Language"; once stored, the row reads in full ("Idioma  Português PT").
- **Русский** chosen and stored: list title "Установки", "Язык  Русский", "Задан. ОВ (%)  85", Варианты,
  "Основные  Вкл", "Сигн.утечки  Выкл", "SmartStart  Выкл", Конфигурация (`v29universal_russkii_stored.png`).
  Lists walked in Русский:

  | List | Read on the screen |
  |---|---|
  | Mode HFT | Режим HFT, Поток 25, Принадлежности, Трубка SlimLine, AB фильтр Нет, Внешн. Увлажн. Нет, Задан. ОВ (%) 85 |
  | Mode PCV | Режим PCV, IPAP, EPAP, Скорость дых. 10.0, Ti 2.0сек., Триггер Средн., Задан. Vt Выкл, Маска Полнолиц., Комфорт |
  | Mode APAP F&P | Режим APAP F&P, Макс.давление 20.0, Мин.давление 4.0, KPAP Выкл, Маска Полнолиц., Комфорт, SensAwake Вкл, Врем.Ramp Выкл, Нач.давление 4.0 |
  | Mode iVAPS | Режим iVAPS, Высота 70inches, Зад.частот.пац 15, Задан. Va 5.2л/мин, MV 7.0л/мин, Vt 466мл, Vt/кг, Auto EPAP Выкл, EPAP, Мин. PS, Макс. PS, Ti Max 2.0сек., Ti Min, Вр.подъем Мин., Триггер Средн., Цикл Средн. |

  The Mode page in Русский keeps its 13 options, HFT last and selected.
- **Türkçe** chosen and stored ("Ayarlar", "Dil  Türkçe", "Hedef BN (%)"); list of Mode PCV (Solunum Hızı,
  Ti 2.0sn, Tetik Orta, Hedef Vt Kplı). **Polski** chosen and stored ("Ustawienia", "Język  Polski",
  "Docel.wilg. (%)"); list of Mode APAP F&P (Ciśn. maks., Ciśn. min., KPAP Wył., Maska Pełnotwarz., Komfort,
  SensAwake Wł.).
- **Español ES** chosen and stored: "Parámetros", "Idioma  Español ES", "HR deseada (%)", Opciones, "Func
  básicas  Activas", "Alerta fuga  Apag", Configuración; Mode HFT (Modo HFT, Flujo 25, Accesorios, Tubo
  SlimLine, Filtro AB No, Humidificad ext No) and Mode PCV (Frec respiratoria, Activación Med, Vc deseado
  Apag, Masc Facial, Confort).
- **Português PT** chosen and stored: "Configurações", "Idioma  Português PT", "HR alvo (%)"; Mode HFT (Modo
  HFT, Fluxo 25, Acessórios, Tubo SlimLine, Filtro AB Não, Humid. Externo Não) and Mode PCV (Freq Resp,
  Trigger Méd, Vc Alvo Desl, Máscara Facial, Conforto).
- **Português** (the Brazilian one the image had), as a control: chosen and stored, it reads as before,
  "Configs", "Idioma  Português", "UR alvo (%)", "Umidificador Ext.", "Acionam  Méd", "Vc Pret  Desl".
- Menu-window pool after start-up: 392 bytes and 10 handles free, the same as v29_7 and v29tp (the
  Language page is not built).

#### Not proven

- **Anything on a device.** The image was not written to a machine.
- **The translations.** The Русский, Türkçe and Polski texts are those of a factory build of this same
  firmware, taken by record number; that is as close to the original as this project can get, but
  nobody who speaks the languages read them on the screen. The texts of this project's packages in those
  languages, and the two language names, are this project's own.
- **Every screen.** The Settings lists named above were read. The Home screen, the patient menus, the
  therapy screen, the alert windows, the Sleep Report and the long messages were not looked at in the
  five added languages.
- **The languages not chosen in the emulator.** English is the start; Français, Deutsch, Italiano, Español
  (5) and Nederlands were stepped through on the row but not chosen in a run of this image; their
  columns are copies of the entries the image had (checked text by text by the unit test).
- **A restart with a language stored**, and **a machine whose stored language the image does not have**:
  not run. With twelve offered, every language v29a or v29_7 can have stored is still there.
- **The donor file is outside the project.** The generator needs
  `ResMedS10Emulator/firmware/asv_firmware-aircurve-37113-SX567-0401.bin`; the patch itself does not
  (every byte is in `patch.json`).
- **What leaves the machine** (data card, modem, reports), as in section 8.4.
