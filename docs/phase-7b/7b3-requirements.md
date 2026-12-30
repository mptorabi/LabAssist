# 7B.3 — Reference Ranges & Evaluation: requirements

Goal: tell an authorized reader where an exact measurement falls relative to a uniquely applicable, reported reference. Never infer a clinical interpretation or replace the laboratory's own flag.

## Acceptance criteria

- **B3-01 — Limits.** Preserve the transcription. Recognize signed decimal pairs, bracket intervals and one-sided limits. Respect equality at each open or closed edge. Compare decimal values without display rounding.
- **B3-02 — Uncertainty.** Retain missing, reversed, ambiguous, unsupported and qualitative references. Explain abstention for unusable references and non-exact or inconsistent measurements. Never pick a convenient fragment of a damaged range.
- **B3-03 — Selection.** Require exactly one applicable range and exclude every alternative. Use completed years at observation, recorded birth sex and authorized laboratory/specimen facts only. Distinguish insufficient context, overlapping matches and no match. Never use list order as priority.
- **B3-04 — Units.** Require a verified result unit or an explicitly unitless test. When a separate reference unit is printed, require compatible listed units and an approved direct conversion if needed. Never convert the stored observation.
- **B3-05 — Lifecycle.** Show reported flag separately from position, with reason and selected range where available. Keep single and grouped previews consistent with details under the same permissions and facts. Protect confirmations against changed context; audit source corrections. Preserve historical data and suppress positions for retired results. Provide a private read-only inventory.

## Exclusions

No population defaults, treatment advice, abnormality alerts, automatic qualitative classification, new unit rules, retrospective population of snapshots, or changes to plotting, history grouping or PDF semantics.

See [contract](7b3-data-contract.md) and [validation](7b3-validation.md).
