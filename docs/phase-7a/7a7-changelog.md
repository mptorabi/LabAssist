# Phase 7A.7 — Changelog

Baseline: `master` after 7A.6. This revision replaces the first 7A.7 package.

- Added a read-only inventory service in `labs/result_structure_inventory.py`. It validates stored V1 structure without loading the source transcription or calling the parser.
- Added the local `summarize_result_structure` command. It reports active and voided counts separately. `--by-reason` adds validated reason subtotals without changing the default counts.
- Added ten synthetic tests in `labs/test_legacy_review.py` covering storage states, reason reconciliation, privacy, read-only behavior, corrections and voiding. Extended `labs/test_report_replacement.py` with one regression for a repeated-label legacy observation and its successor.
- Updated README and product requirements. Documented inventory semantics, controlled reprocessing safeguards and a deferred ordered component design.
- No schema, migration, dependency, catalogue, UI, access, chart or PDF changes. No conversion on upgrade. Reverting this phase requires no database rollback.
