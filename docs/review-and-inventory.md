# Reviewing results and running inventory

**Trends:** In History or Comparison, choose a display unit to review eligible Hemoglobin results together. For example, `142 g/L` displays as `14.2 g/dL` without modifying the source. Check the table for exclusions, reported ranges, flags and calculated positions. Return to **As recorded** to remove the conversion. On a current report, choose the recorded-data PDF or explicitly request a PDF with calculations. See [scope and limitations](phase-7b/7b4-data-contract.md).

**Reference ranges:** enter the reported reference range and optional laboratory flag separately. Preview the calculated position, selected range and reason before saving. For example, a numeric Hemoglobin result of `14 g/dL` satisfies `12-16` but not `<14`. The calculated position is not a diagnosis and never replaces the printed flag. See [supported syntax and limits](phase-7b/7b3-data-contract.md).

**Unit conversion:** open an eligible numeric Hemoglobin (`CBC_HGB`) result, select `g/L` or `g/dL` as the destination and choose **Preview conversion**. Expand **Calculation and source** for the exact product and rule. **Show original only** clears the preview. The reported value, unit and reference range remain unchanged. The single-result preview does not change trend settings or backfill history.

## Unit and reference inventories

Authorized operators can run `python manage.py summarize_units` and `python manage.py summarize_references` from the configured environment. Use a protected, idle copy. These read-only summaries concern stored reviews, not verification of report accuracy. Do not publish counts. See [unit semantics](phase-7b/7b1-data-contract.md) and [reference semantics](phase-7b/7b3-data-contract.md#inventory).

## Run the inventory

Use a configured machine with authorized local database access. Both commands scan all results and write aggregate JSON to the console. For large datasets use a protected offline copy. Do not publish real counts, even without patient names.

```powershell
# State totals for active and voided results
.\.venv\Scripts\python.exe manage.py summarize_result_structure

# Same totals plus stored V1 reason codes for each group
.\.venv\Scripts\python.exe manage.py summarize_result_structure --by-reason
```

The inventory reads stored structure fields, classification and void status in batches. It does not parse original result text, save records, increment revisions or create audit entries. A failed scan is not a partial report.

### Read the output

`active` and `voided` are independent groups. Each observation contributes to exactly one of these states within its group:

| State | Meaning |
| --- | --- |
| `unprocessed` | No structure is stored. This does not establish the age of the result. |
| `parsed` | A valid interpretation is stored. It need not be numeric or eligible for plotting. |
| `ambiguous` | The stored interpretation requires context or has multiple matches. |
| `unsupported` | The stored reason indicates a limit of the supported format. |
| `conflict` | The stored interpretation conflicts with the classification or profile. |
| `invalid` | The stored fields fail V1 validation. This is not a judgment about the original result. |

For **each** group, check:

```text
total = unprocessed + parsed + ambiguous + unsupported + conflict + invalid
```

`unclassified` counts missing recorded classifications across states. `declared_composite` counts only valid `unsupported` records explicitly marked `composite`. Neither is an extra observation.

With `--by-reason`, the counts under `reasons.ambiguous`, `reasons.unsupported` and `reasons.conflict` each sum to their corresponding state. `reasons.unsupported.composite` equals `declared_composite`. Compare both commands only on unchanged data.

## Historical and multi-component results

The original transcription, recorded classification and stored interpretation are different facts. For example, a historical result can be `Not classified`, have `No stored structure` and still display its original value. Empty notes display `Not recorded` in a separate column.

History shows **Test date → Result → Unit → Reported reference range → Classification → Stored format → Notes → Plot eligibility**. History and Comparison use the same eligibility rules. A result without structure follows the legacy rules. With structure, only a valid exact number matching the recorded decimal can qualify. Thresholds and intervals are not plotted as points. The default PDF shows recorded data. Opt-in calculations do not expose parser payloads.

Text such as `A:1; A:2` stays one observation. Neither duplicate labels nor punctuation trigger splitting. Correction, voiding and report replacement operate on the parent result. Replacement retires the previous observation without turning it into multiple records.

The [component design](phase-7a/7a7-design-decisions.md) describes how a future implementation could preserve ordering, duplicate labels and original values. This phase creates no child records and provides no automatic repair or backfill command.
