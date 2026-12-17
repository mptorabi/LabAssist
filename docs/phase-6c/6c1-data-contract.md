# 6C.1 · Plot data contract

## Scope and inputs

Both pages require authentication, `patients.view_patient` and
`labs.view_labresult`. History selects one patient and test; Comparison selects
one patient and up to four tests with optional inclusive `test_date` endpoints.
The chart helpers reject mixed patient scopes. No selection changes the source.

| Recorded input | Display and eligibility rule |
| --- | --- |
| `LabResult.patient_id`, `lab_test_id` | Use identity, never patient names, test names or aliases. |
| `report.patient_id` | Must match the result. No report means no usable report context. |
| `result_kind` | Only `numeric` is plottable. `qualitative`, `text`, empty and unknown classifications stay in the table. |
| `value` | Retain the original text. Parse a temporary copy only as specified below. |
| `unit` | Required; compare the original string exactly. |
| `report.specimen`, `report.laboratory_name` | Both required and matched exactly. Labels require additional report read permission. |
| `reference_range` | Opaque exact string, not a numeric interval. Two empty strings match. Spaces are significant. |
| `test_date` | Horizontal axis; never substitute issue date, collection text or entry time. |
| `notes`, `pk` | Notes remain in the table. Result identity links to recorded data and breaks point-order ties. |

## Procedure

1. Partition by catalogue test ID, unit, reference range, classification,
   specimen and laboratory within the patient scope. Compare strings without
   case folding, whitespace normalization or unit conversion. If unit, specimen
   or laboratory is empty or whitespace-only, isolate that row. A mismatched
   report supplies no context. Report number and report ID are not group keys.
2. Evaluate in this order, stopping on the first exclusion: mismatched report
   patient; absent, qualitative, text or unsupported classification; absent
   unit; unsupported number; missing specimen or laboratory.
3. For the numeric check only, strip surrounding whitespace. Accept an optional
   `+` or `-` and ASCII decimal digits with at most one decimal point. Require
   at least one digit. Accept zero or a finite absolute value in the inclusive
   range `10^-12` through `10^12`. Examples: `-.25`, `+12.`, `0`, ` 12.500 `.
   Exclude `<5`, `1,5`, `1e3`, `NaN`, non-ASCII digits and strings with units.
4. Draw only groups with at least two eligible observations after filtering.
   An otherwise valid singleton gets a minimum-count reason. Invalid members
   never supply a second point. Return all selected rows, including omissions.
5. Sort dots by test date then result ID, ascending. Keep duplicates. Center
   same-day points horizontally, constant values vertically. Coordinates are
   formatted to two decimal places. Ticks use six significant digits and `~`
   when rounded. The exact recorded text is in the table, not the axis labels.

## Examples (synthetic)

Two numeric `U` results, `12.50` and `14`, on separate reports with identical
labels and empty reference ranges form one plot. A third `1` marked qualitative
is table-only. Changing just the second specimen from `Sample A` to `Sample B`
leaves two numeric singletons and no chart. A reader without report permission
gets the same plotting decisions but not those specimen labels.
