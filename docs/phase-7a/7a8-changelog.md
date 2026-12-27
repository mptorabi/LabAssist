# Phase 7A.8 — Changelog

Relative to Phase 7A.7:

- Added `labs/test_structured_consolidation.py` with five integration regressions: two entry routes through export, correction through inventory and void, audit revocation, chart recomputation with legacy data, and stale replacement after a void.
- Extended the existing `labs/test_structured_migration.py` rehearsal with repeated-label text, report preservation, linked value order and a voided-row count. No new migration.
- Updated the [README](../../README.md) and [product requirements](../product_requirements.md). Added [coverage](7a8-requirements.md), [contract](7a8-data-contract.md), [decisions](7a8-design-decisions.md) and an [operator record](7a8-validation.md).

No application behavior, schema, dependencies, catalogue data or historical records are changed by this package. Execution results belong in the operator record, not this changelog.
