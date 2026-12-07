# Sd_Relief — relief on the SD card, stand-alone form (superseded)

**Status: archive.** This is the separate patch that produced the v28 image on 2026-11-21. Since 2026-11-22 the same
record is written inside the KairosPAP, APAP Lowenstein and APAP F&P packages, and every image built from them (v23
to v27 of 2026-11-22) already has it. **Do not apply this package on those images:** `apply_patch.py` refuses them
(their SHA-1 is not the input of this package), and the pointer it writes is already used by the routines of the
three packages.

It applies to one image only:

| | File in `Fase1/Finais/Novos` | SHA-1 |
|---|---|---|
| Input | `..._ordem_ComoQuero_v27a_..._KPAP.bin` (the v27 of 2026-11-21, kept under the label `v27a`) | `9baeb30874b9b67d806dba351792f78234f6a83d` |
| Output | `..._ordem_ComoQuero_v28_..._KPAP.bin` | `7c9b251b347f5f8f16ce0082cc738bc1e56bf5c2` |

Nothing was flashed. Only the ASV line (SX567-0401) is covered.

## What it fixes

The detail file of the SD card has two pressure lines in the running modes CPAP and AutoSet: `Press.2s` (the therapy
pressure, float variable 0x2D) and `EprPress.2s` (the expiratory pressure, float variable 0x91). Only the factory
expiratory relief routine (EPR, 0x080BC080) writes the second one. softPAP (APAP Lowenstein package) keeps the factory
EPR off and writes the relief itself; KPAP (KairosPAP package) takes its relief from the final pressure command.
Neither told the factory code, so the card showed the two lines equal and a pressure support of 0.

## What it changes

Two regions, 388 bytes, plus the two image checksums that `apply_patch.py` recomputes.

| Address | Bytes | What |
|---|---|---|
| `0x0803BE00`–`0x0803BF7F` | 384 | Injected code (`src/sdrelief.c`), in factory-erased flash (all `0xFF` in the input) |
| `0x080F886C` | 4 | Pass-routine pointer of the factory EPR module: `0x0803E549` (`lw_epr_step`, APAP Lowenstein package) → `0x0803BE01` (`sr_epr_step`) |

`sr_epr_step` first calls the routine the pointer held, unchanged. Then, only in the running modes CPAP and AutoSet,
it lowers float variable 0x91 to the lowest pressure the relief in use reaches in a breath:

* softPAP following the breathing: therapy pressure − depth of the softPAP level;
* KPAP following the breathing: a further min(5, therapy pressure − 5) cmH₂O, never below 5.

Nothing else is written. Variable 0x91 is read only by routines that record or summarise (0x080D06F8 for the card,
0x080BD9EC for the lowest pressure of the breath, the summary object built at 0x080E2396): the pressure delivered is,
pass for pass, that of the input image. No hook instruction is patched; no byte lies in the airbreak-plus payload
area (`0x080FCF98`–`0x080FFFFE`) or in the ranges reserved for this project's other packages.

## Use

```
python apply_patch.py <input image> <output image>
python apply_patch.py --revert <patched image> <restored image>
python src/build_payload.py        # recompiles src/sdrelief.c and compares with payload/ and patch.json
```

Apply and revert were run on the two images of the table and give them back byte for byte; the current v27 is refused.
`src/build_payload.py` reports the payload identical (needs `arm-none-eabi-gcc` on the PATH).

## What was tested (2026-11-21, on the v28 image)

* Unicorn, `tools/unit_test_sdrelief.py <v28> <v27a>`: 154 checks, all passed. The therapy variables are equal in the
  two images on every pass except variable 0x91, and 0x91 equals the lowest pressure command of each breath with
  softPAP 1, 2 and 3, with KPAP in CPAP, AutoSet, APAP F&P, AutoSet for Her and APAP, with KPAP and EPR, and with KPAP
  and softPAP together.
* Machine emulator, three runs (Mode page, therapy in APAP F&P, therapy in AutoSet): normal end, no fault, every frame
  equal to the input image's, `sr_epr_step` called once per pass.
* Not tested: a real device, a real SD card file.

## Why it was replaced

The fix was moved to where each relief is produced, so that each package carries its own record and they do not
depend on a fourth one: `kp_epr_step` (KairosPAP), `lw_epr_record` (APAP Lowenstein) and `km_epr_step` (APAP F&P),
chained on the same pointer. See the "Revision 2026-11-22" sections of those three READMEs.

## Files

`patch.json` (regions with old and new bytes) · `apply_patch.py` · `payload/sdrelief_code.bin`, `.lst`, `.sym` ·
`src/sdrelief.c`, `src/build_payload.py` · `tools/make_patch.py`, `tools/annotations.json`,
`tools/unit_test_sdrelief.py`.
