# Patch packages for the AirCurve 10 firmware SX567-0401

Three packages, applied in this order, turn the stock SX567-0401 image into the final images of this
project. Each folder is self-contained: a strict patch tool, the patch data, the injected code as
files, sources, and a `README.md` that explains every change with addresses.

> **Safety.** This is firmware for a medical ventilator. The tools here only read one file and write
> another. Loading an image into a device, and the validation that must come first, is the device
> owner's decision. What was tested, and on which build, is stated at the end of this file.

| # | Folder | From | To | What it adds |
|---|---|---|---|---|
| 0 | `Base iVAPS+AutoEPAP\` | stock image | base image (ASV or For Her) | The product of the open-source airbreak-plus patcher: iVAPS settings, the custom-menu framework, the AutoEPAP control code, font repack, heap expansion, and a few earlier hand-made changes. Repackaged byte for byte; not written by this project. |
| 1 | `Full iVAPS+AutoEPAP\` | base image | menu image | Menu only: order of the iVAPS therapy items, Height and Height Units, the Target Va / MV / Vt / Vt/kg block drawn and selected as one unit, value formats, live preview. |
| 2 | `Learn Targets\` | menu image | Learn Targets image | The Learn Targets item, the Learn Targets page (countdown, Stop Learning), the Targets Learnt page (Accept / Cancel), and what the factory 0401 lacks for its own learning engine to be usable. |

Other items in this folder:

- `check_coexistence.py`, `COEXISTENCE.md`: the proof that the packages coexist, and its last report.
- `airbreak-plus_code_caves_0401.diff`: change to the airbreak-plus patcher's list of usable flash
  that reserves the ranges used by packages 1 and 2.
- `_previous_build_v14_v15\`: packages 1 and 2 as they were before their code was moved (below).
- `Roof 12cmH2O\`: a separate package from other work on this firmware. It applies to the base
  image and is not part of the chain described here (see "Other packages").

## Images and SHA-1

| Stage | ASV | For Her |
|---|---|---|
| stock (one file for both) | `a348127fe65613e53b9f88a719a8a60c1ba4767d` | `a348127fe65613e53b9f88a719a8a60c1ba4767d` |
| after package 0 (base) | `60d7846b5dfb892b3c4e04b60b1f09c73e4a64fe` | `9b102de94cf89526c13b378a76b1572d61f1d0f7` |
| after package 1 (menu, file names with `_v16_`) | `d219d3672f55cd3adb11b3bc166d2a9705339a8f` | `7d1261b40196cbfda373687267a78cfae97406db` |
| after package 2 (Learn Targets, `_v16_…_LearnTargets`) | `644a5f0333fd639e8288bdcc4399e7d3c86e010b` | `6e888e6633360b8c2b4aa6f7dbccc58aa3dbd3a5` |

## Applying the whole chain

Python 3, standard library only. The same `apply_patch.py` is in each folder; it reads the
`patch.json` beside it.

```
python "Base iVAPS+AutoEPAP\apply_patch.py" --model ASV <stock.bin> base.bin
python "Full iVAPS+AutoEPAP\apply_patch.py" base.bin menu.bin
python "Learn Targets\apply_patch.py" menu.bin learn_targets.bin
```

Use `--model ForHer` in the first step for the For Her image; the other two steps recognise the
model from the file. Each step checks the SHA-1 of its input, the original bytes of every region and
the SHA-1 of its output, recomputes the three block checksums, never writes over its input, and can
be undone with `--revert`. `--check <image>` says what an image is; `--list` lists the regions.

## The packages coexist

Two requirements hold for the injected code and data of these packages:

1. no package occupies flash used by another, so that everything is present and intact in the final
   image;
2. packages 1 and 2 stay out of the flash that the airbreak-plus build, which produces the base, can
   assign to its own payloads, including the payloads that the base images do not have.

**Requirement 1** is proved from the stock image by `check_coexistence.py`:

```
python check_coexistence.py --stock <stock.bin> --report COEXISTENCE.md
```

It rebuilds the chain in memory for both models and checks that every package applies to the output
of the one before, that no injected block shares a byte with any region of another package (flash
that the base itself erases, the former font storage, counts as free for the later packages), that
every injected block is intact in the final image, that the later packages write their blocks only
into erased flash, and that no hook in the final image leads into erased flash. The last run passed
every check; `COEXISTENCE.md` is its report, with the allocation map, the erased flash that
remains, every hook and where it leads, and the four sites that more than one package writes on
purpose.

**Requirement 2.** The airbreak-plus build keeps a slot for each of its payloads, enabled or not, in
the area at the end of the image (`0x080FCF98`–`0x080FFFFD`), and uses the font storage freed by its
font repack only for a payload that does not fit there: with the payloads of the commit the base
was built from, ST iBR and AutoEPAP, both at the start of the first freed area. Packages 1 and 2 put
their code in the freed font storage that no slot covers: the end of the first area and the three
smaller areas. They write nothing at the end of the image; in the final images that area is byte
for byte as the base left it. `airbreak-plus_code_caves_0401.diff` removes the four ranges from the
patcher's list of usable flash. With the payloads of that commit the change leaves the patcher's
layout exactly as it was (checked with the patcher's own layout generator); what it adds is that a
later build which runs out of room stops with an error instead of allocating those ranges.

Injected blocks in the final image:

| Range | Bytes | Package | Block |
|---|---|---|---|
| `0x08054238`–`0x080578AB` | 13940 | 0 | AutoEPAP (start of the first freed font area) |
| `0x08057A78`–`0x080580C7` | 1616 | 2 | Learn Targets payload (end of the first freed font area) |
| `0x0805F770`–`0x0805FB53` | 992 | 1 | block selection, live preview and two relocated calculations (four blocks, two 2-byte gaps) |
| `0x080975A4`–`0x08097621` | 126 | 1 | relocated MV calculation |
| `0x080998CC`–`0x0809990D` | 64 | 1 | section stub for Height and the two border gates (three blocks, one 2-byte gap) |
| `0x080FCF98`–`0x080FCFB7` | 32 | 0 | per-mode therapy-screen routine |
| `0x080FCFB8`–`0x080FCFDB` | 36 | 0 | mode-change callback dispatcher |
| `0x080FD498`–`0x080FD52F` | 152 | 0 | variant-ID handler |
| `0x080FF228`–`0x080FF5CF` | 936 | 0 | custom-menu framework |
| `0x080FFCC4`–`0x080FFD01` | 62 | 0 | humidity-target routine |

Between the AutoEPAP block and the Learn Targets payload 460 bytes stay erased
(`0x080578AC`–`0x08057A77`), so that an AutoEPAP built with another compiler, which may be larger,
still fits.

Limits to keep in mind when changing or adding anything:

1. **The Settings list is full.** Its capacity is 79 in the base, and the final image puts 79 items
   in it (69 factory items, 9 from the base, Learn Targets). Another item needs the capacity raised
   (`movs r2, #n` at `0x08061FBA`).
2. **One heap.** The base's custom items, the AutoEPAP state object and the Learn Targets pages are
   all allocated from the firmware heap (213,848 bytes after the base's expansion). No package
   reserves a fixed RAM address. Heap use at run time was not measured.
3. **The patch tools are strict.** A base rebuilt with other airbreak-plus options is a different
   file, so packages 1 and 2 do not apply to it as they are; they have to be rebuilt from their
   sources against it (`Full iVAPS+AutoEPAP\src\rebuild_from_source.py`, `Learn Targets\src\`),
   which now uses addresses that such a base leaves free.

## The previous build

Until this build, packages 1 and 2 placed their code in the area at the end of the image
(`0x080FF5D0`–`0x080FFB33` and `0x080FD530`–`0x080FDB7F`), inside slots of optional airbreak-plus
payloads. Those packages and their images ("v14": `7d6839e1…` / `53d5671c…`; "v15": `b46cc8bf…` /
`593e1a14…`) are kept in `_previous_build_v14_v15\`. The code is the same; only its place in flash
differs, and with it the encodings of the branches that reach it and the 4-byte form of one branch.

## Other packages

`Roof 12cmH2O\` (other work on this firmware; see its own `README.md`) applies to the base image, not
to an image of this chain. As it stands in this folder, `check_coexistence.py` finds that none of its
regions overlaps an injected block of the chain: its code is at `0x0805FB54`–`0x0805FB9D`, directly
after the blocks of package 1 in the same freed font area, and its data at `0x0803FEEC`–`0x0803FF7F`.
It does redirect the same call as packages 1 and 2 (`0x08062414`, the append of the Mask item) and
raises the same list capacity, so it and this chain cannot both be applied as they are; combining
them is a build of its own.

## What was tested

- **Package 0** was not tested here at all: its README describes where the code is and how it is
  connected and makes no statement about behaviour, AutoEPAP pressure control included.
- **Packages 1 and 2, previous build:** tested in an emulator on both models (menus, navigation,
  editing, the Learn Targets screens and their end-of-learning paths); each README lists what was
  measured and what was not. The device owner also ran Learn Targets on a device with the previous
  build and reported that it read, calculated and displayed the targets in the correct fields.
- **Packages 1 and 2, this build:** compared with the previous build in the emulator: 19 scripted
  runs per build on the two models, 601 screen captures, every one identical, the therapy and
  learning state variables equal at the end of every run, no CPU fault. It has not been run on a
  device.
