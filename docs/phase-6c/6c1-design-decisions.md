# 6C.1 · Design decisions

## One decision path, two layouts

`labs.history.grouped_history` consumes a single patient’s selected results. It
builds exact keys, computes at most one exclusion reason per row, then counts
eligible observations per key. `build_history` additionally enforces one test
and flattens charts while retaining the original row order. `comparison_sections`
attaches the test to each section. Both views use `select_related` for test and
report, and share the rules, labels and SVG/table templates. Maintaining a
second grouping loop or parser would recreate the original divergence.

Views scope the query before grouping. A date restriction can legitimately turn
an eligible pair into one table-only observation. A chart number is local to the
rendered page, not a stored series identity. Work is linear apart from sorting
eligible points within groups. The pages still materialize the selected history;
many isolated rows can produce a long Comparison page.

## Prefer fewer charts to invented context

- A value such as `1` can be a code. Neither parsing success nor a catalogue
  input hint establishes a quantitative result. Only a stored `numeric` qualifies.
- Exact recorded labels preserve case, punctuation and spacing. Normalizing them
  might join different observations. Requiring the same report ID instead would
  prevent matching observations from separate reports over time.
- Missing specimen, laboratory or unit does not establish a match. Isolate by
  position, including unsaved fixtures with no unique database ID. Two empty
  range strings may still match under the 6B policy: this permits a raw plot,
  not a claim that a reference interval is known or identical. One empty and
  one populated range cannot match.
- Numeric bounds are inherited rendering guardrails, not physiological limits.
  Decimal magnitude checks avoid context rounding. Local precision of 280 digits
  accommodates the 255-character result field and chart arithmetic. Exact text
  remains authoritative; tick rounding and overlapping points can obscure detail.

## Access and change history

Report labels are selected for grouping but only added for display when the
viewer has `labs.view_labreport` and the report belongs to the result’s patient.
A mismatched link contributes no labels even to a report reader. Hiding labels
does not merge groups. Readers can still infer differences from grouping or
exclusion; result notes are not redacted by this policy. This is not a new
patient-level access boundary.

Plots use current recorded fields, not a historical snapshot. An authorized,
audited correction can therefore change a later chart. No background backfill,
model save or audit event is performed to render a chart. Automatically marking
older rows numeric would silently reinterpret data and was rejected.

## Interpretation limits

Different methods, collection conditions and patient contexts may share all
recorded labels. These are not controlled variables. Scales are independent;
heights and slopes must not be compared between charts. No clinical rule or
external biological data source was added. See the [contract](6c1-data-contract.md).
