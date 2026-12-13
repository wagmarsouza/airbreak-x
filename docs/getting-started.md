# Offline getting started

Use Python 3. These commands inspect or produce files; they do not flash hardware. Keep original images and work on copies. Use your own locally obtained, authorised firmware image; none is included here.

## Inspect a package

```sh
python "patches/Base iVAPS+AutoEPAP/apply_patch.py" --list
python "patches/Base iVAPS+AutoEPAP/apply_patch.py" --check stock.bin
```

The stock image expected by this base package has SHA-1 `a348127fe65613e53b9f88a719a8a60c1ba4767d` and size 1,048,576 bytes. SHA-1 here identifies legacy package inputs; it is not a signature or an authenticity guarantee. Publication file integrity uses SHA-256.

## Documented initial chain

The following is only the base → menu → Learn Targets chain, **not a command to combine the entire catalogue**. The last two steps are also available as a single patch (see "Applying one package on its own" below):

```sh
python "patches/Base iVAPS+AutoEPAP/apply_patch.py" --model ASV stock.bin base.bin
python "patches/Full iVAPS+AutoEPAP/apply_patch.py" base.bin menu.bin
python "patches/Learn Targets/apply_patch.py" menu.bin learn_targets.bin
```

For the documented ForHer branch use `--model ForHer` in the first command. Later steps identify the image by its hash. Output filenames must differ from input filenames. The tool refuses unexpected input hashes/bytes and unexpected output hashes.

```sh
python "patches/Learn Targets/apply_patch.py" --revert learn_targets.bin reverted_menu.bin
```

Revert affects the file, not a device. Avoid `--overwrite` unless replacing an existing output file is intentional.

## Optional packages and variants

Consult [compatibility](compatibility.md), then the package README. `from_vNN` denotes a specific input image, not a universal version range. Archived packages may conflict with current ones. The existing `check_coexistence.py` only examines the packages listed inside it (base/menu/learning and a Roof side-package); it does not prove whole-catalogue compatibility.

```sh
python tools/verify_repository.py
python tools/test_transitions.py --stock /path/to/stock.bin --report local-transition-report.json
python patches/check_coexistence.py --stock /path/to/stock.bin
```

The transition tester rebuilds reachable outputs in memory and checks reversal. An unreachable historical input is reported as untested. It does not emulate therapy or validate pressure delivery. Historical source-rebuilding scripts may refer to external toolchains/emulators and workstation paths replaced by `USER`; adapt these explicitly. The file patchers and patch payload paths remain package-relative.

## Applying one package on its own

No package starts from a factory image. Each one has a variant in its top folder (`.`) whose input is the **base image**, so that it can be applied alone:

```sh
python "patches/Base iVAPS+AutoEPAP/apply_patch.py" --model ASV stock.bin base.bin
python "patches/KairosPAP/apply_patch.py" base.bin base_kpap.bin
```

The base image is the output of [airbreak-plus](https://github.com/m-kozlowski/airbreak-plus) (MIT licence), which builds on [Airbreak](https://github.com/osresearch/airbreak); the *Base iVAPS+AutoEPAP* package repackages that output byte for byte and lists the airbreak-plus option set that produces it. Each package README states, in its first section, the path from the factory image and what the package uses of airbreak-plus. A factory image patched with a different airbreak-plus option set is not a supported input: the tools check the exact SHA-1.

Two packages are exceptions. *Learn Targets* extends the menu of *Full iVAPS+AutoEPAP* and goes with it: the folder `patches/Full iVAPS+AutoEPAP/with_learn_targets/` holds the two as **one patch**, from the base image straight to the image with the menu, the block of Target Va, the live preview and Learn Targets (the same bytes as the two patches applied in sequence). *Sd_Relief* is an archived package for an input that is no longer produced.

```sh
python "patches/Full iVAPS+AutoEPAP/with_learn_targets/apply_patch.py" base.bin ivaps_complete.bin
```

The folders named `from_...` hold the same patch for an input further along the documented chain (see [compatibility](compatibility.md)); they are not needed to apply a package alone. The variants on the base image are tested one at a time: applying several of them in sequence on the same image is not supported unless a `from_...` variant exists for that input.
