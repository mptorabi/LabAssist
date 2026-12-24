# Phase 7A.2 — Structured result storage

Baseline: `876763d`. [Contract](7a2-data-contract.md) · [Decisions](7a2-design-decisions.md) · [Changelog](7a2-changelog.md)

## Acceptance gates

1. Upgrade SQLite from labs 0013 to 0014 without changing any existing result, link, revision, void flag or audit JSON. All ten new columns must be NULL. Exercise `labs.test_structured_migration`.
2. Round-trip seven shapes, refusal states and the precision boundary. Reject invalid combinations, including partial NULL states, at database level and invalid decimal spellings at model validation. Exercise `labs.test_structured_storage`.
3. Keep entry unprocessed and preserve legacy audit keys. Reject stale source corrections on synthetic populated rows. Verify rollback, notes corrections and void snapshots.
4. Run the full regression suite. With synthetic data, review standalone and grouped entry, correction, replacement, replay, permissions, history, comparison and PDF. No new controls or automatic interpretation are expected.

## Upgrade boundary

Start with a clean isolated clone and disposable SQLite data. Review `manage.py migrate --plan` before `manage.py migrate`. SQLite may rebuild the results table for the constraint; allow space and exclusive access. Before any real upgrade, stop writers and verify a restorable [backup](../backup-restore.md). Reversing 0014 drops all derived columns. For recovery restore matching code and the verified pre-upgrade database together; account for any later writes first.

Delivery is not validation. Record operator evidence separately. Parsing and production derivation remain deferred.
