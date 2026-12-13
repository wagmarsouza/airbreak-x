# Validation of this publication

Publication checks performed on 2026-12-06 and repeated on 2026-12-12, after the revision of the packages KairosPAP, Res Hour Counter, APAP Lowenstein, PCV, APAP F&P, HFT and All languages. These results are distinct from historical package reports.

| Check | Result | Scope |
|---|---|---|
| Publication inventory / SHA-256 | 910 / 910 package files passed | Included files match the publication manifest; source hashes also retained. |
| Syntax and structure | Passed | Packaged Python syntax, JSON parsing, patch-region bounds and referenced payload sizes. |
| Patch catalogue | 42 manifests, 58 model-specific transitions | Exact hashes indexed; not 58 independent features. |
| Offline reconstruction and reversal | 57 / 58 passed; 0 failed; 1 not tested | Expected old/new bytes, output SHA-1, block CRCs and byte-exact restoration of each reachable input. |
| Base/menu/Learn Targets coexistence | Passed | Scope of the existing checker only, including its Roof side-package overlap analysis. Not a whole-catalogue runtime test. |

The one untested transition is the **archived `Sd_Relief` ASV package**, input SHA-1 `9baeb30874b9b67d806dba351792f78234f6a83d`. That historical input is not reachable from the supplied stock image through the packaged transitions. The package is preserved as superseded history, not reported as tested.

- [Machine-readable transition results](offline-transition-results.json)
- [New coexistence report](coexistence-publication.md)
- [Publication manifest](publication-manifest.json)
- [All variant hashes](compatibility.md)

## Reproduce the checks

```sh
python tools/verify_repository.py
python tools/test_transitions.py --stock /path/to/S10-ASV-SX567-0401_All.bin --report local-transition-report.json
python patches/check_coexistence.py --stock /path/to/S10-ASV-SX567-0401_All.bin
```

The complete stock image is required only for the last two commands and is not distributed. The transition tester reconstructs images in memory; it writes only the optional JSON report. The integrity CI runs without a stock image and therefore does not rerun those reconstruction checks.

## Evidence boundary

No device was flashed and no new therapy emulation, hardware-bench measurement or clinical evaluation was performed for this publication. Historical screenshots, simulator results and reported observations remain in their package documentation with their original scope. They were not independently repeated here.

A correct binary transformation demonstrates that the package produces its declared bytes. It does not establish correct respiratory-event classification, safe pressure control, equivalence to a commercial algorithm, whole-catalogue coexistence, or clinical efficacy. The source documentation itself contains prototype and untested-hardware limitations; those remain applicable.
