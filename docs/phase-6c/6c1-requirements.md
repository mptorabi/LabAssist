# 6C.1 · Unified comparability rules

**Baseline:** Phase 6B, `2d7c2c71ba03dac8f6e52db9e8294253d4e8a5e3`.
This is a read-only display change. “Comparable” means eligible to share a plot
under a software policy. It is not a statement of clinical equivalence.

## Problem

History used unit labels to partition a test, while Comparison also considered
report context. Parsing a numeric-looking string could admit a qualitative code,
a text identifier or an unclassified value. A user could therefore see different
series on two pages for the same observations. Comparison also displayed report
labels to users who could read results but not reports.

## Acceptance criteria

1. Given the same patient, catalogue test and selected observations, both pages
   must agree on series membership, point order and the exclusion reason per
   result. Section order and page-local chart numbers are not identifiers.
2. Require explicit numeric classification, a supported decimal, a unit and
   compatible report context. Never infer missing facts. Apply the
   [data contract](6c1-data-contract.md) after filtering, before counting points.
3. Keep every in-scope observation in a table, with a result link and either a
   chart link or an explanation. Preserve existing History order and inclusive
   Comparison dates. Do not average, connect or deduplicate observations.
4. Require patient and result read access. Restrict specimen and laboratory
   labels to report readers. A report belonging to another patient must never
   contribute its labels or qualify a result for plotting.
5. Reading these pages must not rewrite results, reports, revisions or audit
   history. Preserve standalone and legacy records. Use no new external assets,
   dependencies or migrations. Avoid one report query per result.

## Boundaries

No changes to entry, correction, catalogue, export, authorization assignment or
schema. No date repair, duplicate handling, voiding, unit mapping, inferred range,
method matching or biological interpretation. The requirements specify display
behavior; they do not introduce a reference interval or clinical threshold.

See [decisions](6c1-design-decisions.md) and [verification](6c1-validation.md).
