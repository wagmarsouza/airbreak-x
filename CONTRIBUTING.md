# Contributing

Keep each patch tied to exact firmware and input/output hashes. Document changed addresses, hooks, code-cave allocation, dependencies, intended behaviour and reversal. Preserve provenance and licence notices.

State which checks were actually run: static checks, offline apply/revert, emulator, physical bench or clinical evaluation. Never promote a result to a stronger evidence category. A screenshot or passing hash does not establish clinical safety.

Run `python tools/verify_repository.py`. If you have the matching local stock image, run `python tools/test_transitions.py --stock <path>` and retain the report. Do not commit complete firmware, SD recordings, secrets, personal data or generated local test images. Update the publication manifest intentionally when package files change.

The legacy package scripts are retained for reproducibility, not guaranteed to be turnkey on a new workstation. Explain path/toolchain changes separately from payload behaviour changes.
