# 7B.2 — Unit conversion requirements

An authorized reader can request a separate preview on the individual result detail page. The only active test is Hemoglobin (`CBC_HGB`). A destination is offered only for an explicit direction. Show the reported observation even when conversion is unavailable.

| ID | Acceptance criterion |
| --- | --- |
| B2-01 | Convert 13.5 g/dL to 135 g/L and 135 g/L to 13.5 g/dL. Keep the source, reference range, revision and audit unchanged. Allow return to the original view. |
| B2-02 | Enforce result read permissions, patient ownership, active status, source identity and direct rule membership. Neither catalogue suggestions nor request parameters authorize another rule. |
| B2-03 | Explain missing prerequisites. Never treat bounds, intervals, qualitative, unresolved, unsupported, unclassified or damaged observations as exact numbers. Never infer missing snapshots. |
| B2-04 | Cover every enabled direction with independent reference values, round trips, precision limits and tie cases. Separate exact arithmetic from presentation. |
| B2-05 | Identify the source revision, versions, rule, factor and reference. Re-read the current observation on every request. Reject stale inputs and suppress retired observations. |

## Boundaries

No new write endpoint, migrations, dependencies, backfill, clinical interpretation, conversion of reference ranges, chart pooling, comparison changes, PDF changes or export of derived values. No automatic selection of a preferred unit. Adding another direction requires the evidence described in [design decisions](7b2-design-decisions.md).
