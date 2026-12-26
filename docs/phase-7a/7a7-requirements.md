# Phase 7A.7 — Legacy compatibility and multi-component design

Baseline: `master` after Phase 7A.6.

## Operator inventory

From the configured repository root, an authorized local operator may run:

```sh
python manage.py summarize_result_structure
python manage.py summarize_result_structure --by-reason
```

The default report is flat within each lifecycle group. The optional flag adds a nested `reasons` object to each group. Only validated V1 codes are counted; the command never derives a missing reason from text.

The command scans all result rows on the default database and returns aggregate JSON on stdout. Local shell and database access are the security boundary; there is no web endpoint, patient filter, record export or apply mode. Treat small counts as sensitive. Do not publish output. Prefer a protected offline copy for large scans or reproducible comparisons. This is not a clinical review or a count of patients.

## Acceptance criteria

- Active and voided counts reconcile independently, including empty datasets. Distinguish absent storage, valid outcomes and invalid structures. Classification is a separate dimension.
- No source parsing, writes, identifiers, raw values or per-record diagnostics. Unchanged data yields identical counts. No automatic repair or migration.
- In detailed mode, reason counts reconcile with each parent status and do not change the default counters. Show zero counts for unused codes. Never expose unvalidated reason strings.
- Existing audited corrections, voiding and report replacement preserve the parent lifecycle. Repeated labels, punctuation and apparent component boundaries do not create observations.
- Keep history, comparison, plotting, PDF and permission behavior unchanged. Future backfill and component storage are design only.

See [data contract](7a7-data-contract.md), [decisions and deferred design](7a7-design-decisions.md), [changelog](7a7-changelog.md) and [validation](7a7-validation.md).
