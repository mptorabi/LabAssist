# 7B.3 — Reference data contract

## Stored facts

`LabResult.reference_range` remains the original transcription (up to 255 characters). `laboratory_flag` is verbatim optional text (64 characters, default empty). It is not an input to calculation. `reference_review` is a nullable, non-editable JSON snapshot. Null means **unreviewed**, not an empty printed reference. Reviewed blank input has status `missing`.

The audited writer parses on creation and when the reference text changes. An unrelated correction does not populate a historical snapshot. Clients cannot supply the derived object. Stored data must equal a fresh parse including original text, types and key set; inconsistency blocks evaluation.

## Grammar and snapshot

`schema: 1`, `parser: reference:1`, `source: reported`, `original`, `status`, `ranges` (ordered). Each part retains `raw` and `kind`; recognized parts carry `conditions` and `unit` (empty if omitted). Numeric parts have `lower`, `upper` as decimal strings and `lower_closed`, `upper_closed` as booleans; an absent edge and its closure are null. Qualitative parts carry `expected`.

- `4-6`, `−۲٫۵–۳`: inclusive pairs. Western, Arabic and Persian digits supported. `[4,6)`, `(4,6]` and other bracket combinations express closure. `<`, `>`, `<=`, `>=`, `≤`, `≥` are single limits. Reversed and empty intervals are invalid; `[5,5]` is valid.
- A separate unit follows whitespace, e.g. `120-160 g/L`. Unit case matters. No separate unit means the reviewed measurement scale, not a catalogue default.
- Recognized qualitative words: negative, positive, non-reactive, reactive, not detected, detected. No qualitative comparison rule is approved.
- Separate alternatives with `;` or a line break. Prefix conditions before `:` and join with `&`, e.g. `female & 0-19 years: <6; 20-99 years: <4`. Age bands are inclusive integer years. Sex labels are male, female or intersex. `lab=Site A & specimen=Serum: 12-16` uses trimmed case-insensitive equality, not synonyms.
- Status precedence: `missing`, `invalid`, `unsupported`, `ambiguous`, `parsed`. Mixed kinds or multiple ranges with an unconditional alternative are ambiguous. A parsed snapshot alone never guarantees evaluability.

## Read-time output

`Position(status, reason, selected, selection)` is not persisted. `selected` is a one-based index or null. A unique match may still be unusable. Age uses the test date, not today; unknown or inconsistent dates cannot establish age. Hidden linked reports supply neither age validation nor laboratory/specimen facts. Method, fasting, adult population and other condition qualifiers lack verified inputs in this version.

Each condition set is true, false on any contradiction, otherwise unknown if evidence is missing. Multiple true sets yield `Ambiguous reference`; unresolved alternatives yield `Insufficient context`; all false yields `No applicable reference`. Only one true and all others false permits comparison.

Require an exact verified numeric `base:1` value and current matching unit review. An explicitly unitless test allows no separate unit. For different listed units use the exact approved [7B.2 product](7b2-data-contract.md), not rounded display text. Outcomes: `Below reported range`, `Within reported range`, `Above reported range`, `Incompatible unit` or `Not evaluable`. Equality at an excluded lower/upper edge is below/above respectively. Invalid or inactive sources cannot produce a numeric position.

## Inventory

`python manage.py summarize_references` emits aggregate JSON only. Group priority: `voided`, then `superseded` (parent replaced), else `active`. Within each group `total` equals `unreviewed + inconsistent + missing + invalid + unsupported + ambiguous + parsed`. Absent counters mean zero. `flag_present` (nonblank) and `conditional` (consistent snapshot containing conditions) overlap states; do not add them. Reviewed rows are re-parsed for consistency only. No patient evaluation, write, audit event or repair. Keep even counts private.
