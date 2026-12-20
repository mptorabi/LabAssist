# Phase 6C.7 — Consolidation and acceptance requirements

Base: `1ac69f5` (6C.6). This is an integration candidate, not a record of successful validation.

## Phase 6C coverage

| Contract | Required behavior across workflows |
| --- | --- |
| [6C.1 Plot eligibility](6c1-data-contract.md) | History and comparison agree. Removing one of two eligible points removes the chart, not the remaining observation. |
| [6C.2 Dates](6c2-data-contract.md) | Reject a correction beyond the issue date without changing the revision, writing an event or invalidating an otherwise valid review. |
| [6C.3 Submissions](6c3-data-contract.md) | A consumed creation token cannot recreate a retired report. A stale replacement must not consume another receipt. |
| [6C.4 Voiding](6c4-data-contract.md) | Retain earlier void reasons and revisions. Exclude retired values from current histories and newly generated PDFs. |
| [6C.5 Replacement](6c5-data-contract.md) | Replace the whole report or nothing. Preserve navigation between valid neighbors. Do not expose identifiers across patient boundaries. |
| [6C.6 Access](6c6-data-contract.md) | Recheck audit grants on each request. An archived record remains read-only even for an editor. |

## Acceptance gates

1. Run Django system, migration drift and pending migration checks on a prepared synthetic installation. Inspect the plan; no 6C.7 migration is expected.
2. Run `labs.test_consolidation`, the earlier feature suites and the full suite, including the legacy migration regression. Record failures, skips and exceptions separately.
3. Exercise correction, void, replacement, history, comparison, PDF and audit grant changes with synthetic records and non-superuser accounts. Check the downloaded document, not just its HTTP status.
4. Record operator evidence before closing this phase. Do not infer acceptance from earlier phases or from a test count.

See [integrity contract](6c7-data-contract.md), [decisions](6c7-design-decisions.md) and [changes](6c7-changelog.md).
