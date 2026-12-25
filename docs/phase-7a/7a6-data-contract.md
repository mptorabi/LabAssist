# Phase 7A.6 — Read contract

`grouped_history` consumes pre-scoped observations for one patient. Each row retains `result`, adds a public `stored_format` label and has either an exclusion `reason` or a `chart_number` with empty reason. Report labels are permission-dependent. Template output is escaped.

| Stored state | Display | Effect on an otherwise eligible row |
| --- | --- | --- |
| All ten fields null, or absent on a legacy projection | No stored structure | No veto |
| Valid exact, matching plot decimal | Exact number | No veto |
| Valid bound / range | Threshold / Interval | Exclude |
| Valid category / ordinal / unavailable / text | Qualitative category / Ordinal category / Unavailable result / Free text | Exclude |
| Ambiguous / unsupported / conflict | Ambiguous format / Unsupported format / Classification or rule conflict | Exclude |
| Partial projection, invalid V1 data or mismatching eligible decimal | Inconsistent structure | Exclude |

Raw numeric input must independently pass the existing ASCII plain-decimal check: zero or absolute magnitude from 1e-12 through 1e12 inclusive. A valid exact payload with a non-plottable source can still display Exact number; it cannot supply the point. No claim of full source re-verification is made.

Require two eligible active rows per matching test, unit, reference range, classification, specimen and laboratory. Missing unit, specimen or laboratory prevents plotting. Sort points by test date then primary key. Never average duplicates.

PDF reads defer V1 fields for both lists. Earlier rows are active, same patient and catalog test, outside the report and strictly before that test's earliest included date. Show at most 100 newest eligible earlier rows with the total. No parser keys, reason codes or payloads are appended.
