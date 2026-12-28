# 7B.1 requirements — unit management

Baseline: 7A.8 (`4260b80`). The operator must be able to transcribe the source unit, see how it is recognized and review its fit for this test without changing the report. The warning is advisory. The [contract](7b1-data-contract.md) defines the terms below.

## Acceptance criteria

- **B1-01 — Preserve spelling.** `µmol/L`, `μmol/L` and `umol/L` must share one stable key while retaining the original text, including surrounding spaces. Do not fold case or substitute similar characters generically.
- **B1-02 — Separate identity and fit.** Reject conflicting registry definitions. Distinguish absent, ambiguous and unknown units; none gets an identity. Accept valid source text even when unexpected. Show a separate warning for a recognized unit outside a test's suggestions.
- **B1-03 — Review by row.** Provide an explicit coverage policy for every bundled definition. Never impose another row's suggestion on a custom test. With unchanged input and rules, single and report previews must agree with the saved assessment. Never trust a client-supplied assessment.
- **B1-04 — Preserve lifecycle.** Only authorized source corrections can change the recorded unit. Refresh its assessment and audit before/after atomically. Preserve unrelated structure and retired assessments. Reject stale confirmations and revisions; replay must not duplicate a write. Derive new assessments for replacement rows.
- **B1-05 — Preserve history.** Upgrading and inspecting a 7A.8 copy must preserve existing rows, source fields, structure, relationships and audit history. Unreviewed records remain readable. Inventory must neither reprocess nor emit individual records.

Existing read, correction and restricted review permissions apply, including direct URLs. No conversion, clinical judgment, reference-range analysis, backfill or merging of history/chart groups. See [validation](7b1-validation.md) for planned evidence, not acceptance results.
