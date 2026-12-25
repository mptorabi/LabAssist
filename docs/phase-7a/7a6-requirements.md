# Phase 7A.6 — Mixed result review

Baseline: `ce5d48293b45a76a764116973b67493fe3867e08` (7A.5). This is a read-only change. See [acceptance cases B09–B12](7a1-acceptance-cases.md).

- **R1** History and Comparison must display recorded text, explicit classification, public stored format and chart decision separately. Escape source text. Never substitute canonical decimals or codes.
- **R2** Identical patient, test and date selections must yield identical series membership, point order and exclusion reasons. Preserve matching on exact contextual labels, even when hidden.
- **R3** Keep legacy eligibility. Structure may exclude a point but cannot create one. Keep non-plotted active observations in the table.
- **R4** Current and earlier PDF results must use recorded values and classification, independent of plot eligibility. Keep report access checks, history limits, retirement rules and unsupported-character refusal.
- **R5** No parser execution on read, bulk changes, new permissions, clinical interpretation, schema changes or new dependencies.

[Contract](7a6-data-contract.md) · [Design](7a6-design-decisions.md) · [Validation](7a6-validation.md) · [Changes](7a6-changelog.md)
