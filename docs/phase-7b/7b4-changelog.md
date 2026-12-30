# 7B.4 — Changelog

Base: `8fab9174baa489179b83b48bdc787359925fb03d` (7B.3).

- Added shared read-only measurement, reference and source selection in `labs/trends.py`.
- Updated History and Comparison with unit selection, exact display values, provenance, context separation and per-row reference decisions. Preserved recorded data and reasons for non-points.
- Updated report detail and PDF paths: optional software calculations, printed flags, consistent active history and explicit scope. Recorded-only download remains the default.
- Restored `labs/management/commands/summarize_references.py`, absent from the base but referenced by 7B.3 tests. It reports aggregate local counts, not patient identifiers, and performs no backfill. Keep output private.
- Added `labs/test_trends.py` and scoped the existing empty-notes assertion to the notes cell. Updated README and phase documentation.

No migrations, dependency changes or catalogue installation. Check [validation](7b4-validation.md) before release. For a source-only rollback, stop the server and restore the prior source without reversing 7B.3 migrations. For data recovery use the [restore procedure](../backup-restore.md) in a separate directory first.
