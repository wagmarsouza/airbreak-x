# airbreak-x

**Documented SX567-0401 firmware patches, source payloads and research evidence.**

[Português](README.pt-BR.md) · [Getting started](docs/getting-started.md) · [Compatibility](docs/compatibility.md) · [Validation](docs/validation.md) · [Credits](docs/provenance.md) · [Patch differences (PT)](docs/patch-differences.pt-BR.md)

airbreak-x brings together documented patches for an AirCurve 10 / AirSense 10 SX567-0401 research project: the iVAPS menu arrangement, Learn Targets integration, interface customisation and experimental therapy extensions. Each package records what it changes, which exact image it accepts and which evidence supports it. Learn Targets and the iVAPS menu layout are developments of this project; incorporated components are credited only where used.

> **Experimental medical-device firmware research.** File integrity and emulator results do not establish safe pressure delivery, clinical effectiveness or suitability for patient use. Some packages change therapy control. No clinical validation is claimed. HFT and PCV are proofs of concept, not validated life-support implementations.

## Interface preview

![Learn Targets interface from the archived emulator evidence](patches/Learn%20Targets/screens/asv_item_and_learn_targets_page.png)

Learn Targets navigation, from the package's existing emulator evidence. This is an interface illustration, not a clinical result.

## Scope and compatibility

- The target documented here is **SX567-0401**. ASV and ForHer support depends on the individual package and variant.
- Each `patch.json` declares exact input/output SHA-1 hashes. A matching product name alone is insufficient.
- Packages are **not freely stackable**. Follow a variant whose input hash matches your current image.
- This repository contains patches, injected payload fragments and evidence; it does not distribute complete stock firmware or personal SD recordings.
- APAP brand references identify inspiration/reconstruction work, not manufacturer code equivalence, endorsement or certification.

## Patch catalogue

| Package | Purpose |
|---|---|
| [All languages](patches/All%20languages/README.md) | Language selection and language-pack variants. |
| [APAP F&P](patches/APAP%20F%26P/README.md) | Experimental pressure-response reconstruction and SensAwake-style behaviour. |
| [APAP Lowenstein](patches/APAP%20Lowenstein/README.md) | Experimental APAP response and softPAP-style relief. |
| [Auto Light](patches/Auto%20Light/README.md) | Persistent display/key automatic-light setting. |
| [Base iVAPS+AutoEPAP](patches/Base%20iVAPS%2BAutoEPAP/README.md) | Byte-exact packaging of the upstream-derived base images. |
| [Col Pallete](patches/Col%20Pallete/README.md) | Blue/Pink colour-palette selection. |
| [Full iVAPS+AutoEPAP](patches/Full%20iVAPS%2BAutoEPAP/README.md) | iVAPS menu layout, target values and live preview. With Learn Targets as [one patch for the whole block](patches/Full%20iVAPS%2BAutoEPAP/with_learn_targets/README.md). |
| [HFT](patches/HFT/README.md) | High-flow-therapy proof of concept; not a Lumis HFT conversion. |
| [KairosPAP](patches/KairosPAP/README.md) | KPAP-inspired comfort layer and pressure-recording changes. |
| [Learn Targets](patches/Learn%20Targets/README.md) | UI and integration for the existing factory learning engine. Goes with the Full iVAPS menu: see the single patch there. |
| [PCV](patches/PCV/README.md) | Experimental pressure-controlled ventilation and optional volume target. |
| [Permode](patches/Permode/README.md) | Therapy-screen layout follows mode changes immediately. |
| [Ramp Auto](patches/Ramp%20Auto/README.md) | Extends the automatic-ramp behaviour to additional modes. |
| [Res Hour Counter](patches/Res%20Hour%20Counter/README.md) | Run-hour-counter reset with confirmation; changes maintenance history. |
| [Roof 12cmH2O](patches/Roof%2012cmH2O/README.md) | Selectable AutoSet For Her obstructive-apnoea response ceiling. |
| [Sd_Relief](patches/Sd_Relief/README.md) | Superseded standalone SD relief-recording patch; archive only. |
| [_previous_build_v14_v15](patches/_previous_build_v14_v15/README.md) | Historical menu/Learn Targets builds with older flash placement. |

## Start here

```sh
git clone https://github.com/wagmarsouza/airbreak-x.git
cd airbreak-x
python tools/verify_repository.py
python "patches/Base iVAPS+AutoEPAP/apply_patch.py" --list
```

Python 3 is sufficient for the packaged file patcher. Rebuilding payload sources and rerunning emulator experiments have additional dependencies described in each package; some historical scripts still need local paths adapted.

See [Getting started](docs/getting-started.md) for offline inspection and the documented three-package base/menu/Learn Targets chain. This repository does not automatically flash a device.

## Repository layout

```text
patches/        Original package layout, sources, payloads, screenshots and historical reports
docs/           Navigation, compatibility, provenance and publication validation
tools/          Repository-integrity verification and offline transition tests
.github/        Integrity CI and issue templates
```

The [original collection README](patches/README.md) describes the early three-package chain, not all later packages. Its coexistence report has the same limited scope. The [compatibility table](docs/compatibility.md) indexes all packaged variants by hash.

## Evidence and contributions

Read [validation scope](docs/validation.md) before interpreting a passing check. Report the package path, input/output hashes, command, tool versions and observed result. Separate file checks, emulation, hardware-bench measurements and clinical claims. Do not upload patient recordings, device identifiers or complete firmware dumps in issues.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [provenance/licensing](docs/provenance.md). Existing third-party licence notices are preserved; publication does not relicense manufacturer firmware or grant a new blanket licence over all materials.
