# Provenance and licensing

- Incorporated component in the Base iVAPS+AutoEPAP package: [m-kozlowski/airbreak-plus](https://github.com/m-kozlowski/airbreak-plus/).
- Original Airbreak project: [osresearch/airbreak](https://github.com/osresearch/airbreak).
- Collection maintainer: [wagmarsouza](https://github.com/wagmarsouza).

The base package incorporates iVAPS support, the custom-menu framework and AutoEPAP control code from airbreak-plus. This credit applies to those incorporated components. The separate Full iVAPS+AutoEPAP menu arrangement and Learn Targets integration are developments of airbreak-x; this attribution does not extend to them. It documents comparison against commit `8bdccf4d243b5e0219cc18a1ab21c7a244098efe`, including compiler-related differences and incomplete byte-for-byte source reproduction. This is a historical attribution, not a claim that the current upstream head produces the exact base image.

The upstream MIT notice is preserved at [its original package location](../patches/Base%20iVAPS%2BAutoEPAP/src/airbreak-plus-LICENSE.txt) and [THIRD_PARTY_LICENSES/airbreak-plus.txt](../THIRD_PARTY_LICENSES/airbreak-plus.txt). It applies to the upstream materials it covers, not automatically to manufacturer firmware or every new document in this collection. Existing notices remain authoritative. No blanket licence is newly assigned to other original research materials in this initial publication; contact the maintainer about reuse where a licence is absent.

Product names and trademarks remain with their owners. The collection is independent and does not claim endorsement by ResMed, Fisher & Paykel, Löwenstein, KairosPAP or the upstream maintainers. Experimental reconstructions must not be described as the original proprietary algorithms.

## Publication provenance

The local `Fase1/Patches` collection was copied into `patches/`, preserving its internal directory relationships. `SD_Gravacao.zip` contains respiratory EDF recordings and was excluded. Local verbose logs and caches were excluded. Workstation username strings were replaced by `USER` in textual files; these placeholders are not portable build-path configuration. No payload bytes were edited. Full stock firmware images are not included.

[publication-manifest.json](publication-manifest.json) records each included file's source and publication SHA-256, size and whether path text was redacted. Existing evidence reports were retained, not relabelled as newly run tests. [Validation](validation.md) records checks performed specifically for this publication.
