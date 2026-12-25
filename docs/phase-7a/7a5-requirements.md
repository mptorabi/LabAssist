# Phase 7A.5 — Structured persistence requirements

Baseline: `fe751db6ca512bd28b7ca3b8608c944b86b63aec` (7A.4). Requires the existing labs 0014 schema. Feature branch only until operator validation.

1. Keep the exact submitted text, explicit classification and test identity. Save a separate V1 outcome for each new result through the supported audited entry paths. Never use browser-supplied payloads.
2. Review must not write. Bind confirmation to the cleaned proposal, outcomes, versions and existing submission and similarity context. A changed review must not consume the receipt.
3. Recompute only for changed source text or classification. Preserve metadata-only edits, including the absence of provenance on legacy rows. Keep identity and derived fields outside the correction allowlist.
4. Maintain the revision, authorization, reason, replay and atomicity guarantees. Retain old structures on void and replacement; derive successors independently. Audit both changed and cleared fields.
5. History and Comparison must retain legacy eligibility and only narrow eligibility for attempted structures. Do not expand PDF output, interpret results, migrate rows, enable custom profiles or add a bulk processing job.

See the [contract](7a5-data-contract.md), [decisions](7a5-design-decisions.md), [change inventory](7a5-changelog.md) and [operator gates](7a5-validation.md). Relevant design cases: [B02 and B04–B09](7a1-acceptance-cases.md).
