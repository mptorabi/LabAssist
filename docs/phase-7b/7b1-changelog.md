# 7B.1 changelog — candidate based on 7A.8

- Added an explicit V1 spelling registry and advisory fit policies for bundled and custom tests.
- Added `labs.0015_unit_review` after `0014_structured_result_storage`. One optional JSON field, no historical classification or catalogue reinstall.
- Added unit feedback to individual and report previews, saved result/report details and the correction page. Reported units remain the source of truth.
- Bound assessments to confirmation proofs (`labs.review.v3`), audited creation and unit corrections. Close open forms and start a fresh review after upgrade.
- Added `summarize_units` for private aggregate inspection, synthetic unit and migration tests, and replacement regression coverage.
- Updated [setup and upgrade instructions](../../README.md) and documented [acceptance criteria](7b1-requirements.md), [storage](7b1-data-contract.md) and [decisions](7b1-design-decisions.md).

No new dependency, conversion engine, chart regrouping, automated interpretation or historical rewrite. The Git backup covers source history only. Follow [backup and restore](../backup-restore.md) separately for local data. Execution and acceptance remain pending in the [validation record](7b1-validation.md).
