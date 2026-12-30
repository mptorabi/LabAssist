# 7B.4 — Unified Comparison, Trends & Reporting

## Scope and acceptance criteria

Users with result access can review one patient's observations without changing any stored source, review, revision or audit event. Report access is required to see report labels and export a PDF. This is a review aid, not a clinical interpretation.

- **B4-01 — Common scale.** Start with recorded units. Offer an explicit display unit for eligible CBC_HGB observations. Keep source, exact display value, destination and rule visible. A compatible 13.5 g/dL, 142 g/L and 14.8 g/dL series must show three points on the selected g/dL axis.
- **B4-02 — Identity.** Never merge patients, test identities, classifications, different specimens or laboratories solely because unit labels match. Missing context cannot establish equivalence. Explain exclusions.
- **B4-03 — References and points.** Keep ranges and laboratory flags per observation. Do not apply a shared band to changing limits. Never replace bounds, intervals, qualitative or unresolved values with invented numbers. Preserve the table when no chart is possible.
- **B4-04 — Consistency.** The same observation, permissions and unit selection must produce equivalent measurement and reference decisions in History, Comparison and opt-in PDF calculations. Default PDF remains recorded-only. Export history is related evidence, not automatically a comparable series.
- **B4-05 — Integrity.** Exclude voided results and superseded reports from active trends. Reject inconsistent exports, hidden context disclosure and invalid display parameters. Retain existing access and no-store controls.
- **B4-06 — Operations.** Check query growth and elapsed time on synthetic histories, confirm no schema changes on a migrated 7B.3 installation, and rehearse restoration before rollout.

No automatic unit inference, chained conversions, reference rewriting, interpolation, diagnosis, new persistence, migration or catalogue installation is part of this release.

See [contract](7b4-data-contract.md), [design](7b4-design-decisions.md) and [acceptance record](7b4-validation.md).
