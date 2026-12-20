# Phase 6C.6 — Access and audit contract

All listed permissions are cumulative (AND). Use active authenticated accounts. Django group and direct grants both count. Active superusers have all permissions; do not use them for negative acceptance checks.

- P = `patients.view_patient`
- R = P + `labs.view_labresult`
- H = R + `labs.view_labreport`
- A = `core.view_recordaudit` (existing permission)

| Operation | Minimum grants |
| --- | --- |
| Patient list, demographics, patient correction page | P |
| Patient entry | P + `patients.add_patient` |
| Result detail, clinical history, comparison, void archive, result correction page | R |
| Result entry | R + `labs.add_labresult` |
| Report list, detail, correction page and eligible PDF | H |
| New report entry | R + `labs.add_labreport` + `labs.add_labresult` |
| Correction POST | Corresponding page permissions + `patients.change_patient`, `labs.change_labresult` or `labs.change_labreport` respectively |
| Void | R + `labs.void_labresult` |
| Replace | H + `labs.add_labreport` + `labs.add_labresult` + `labs.void_labresult` + `labs.replace_labreport` |
| Patient audit | P + A |
| Standalone result audit | R + A |
| Linked result or report audit | H + A |
| Patient admin | Staff + P + A, view only |
| Result admin (including standalone rows) | Staff + H + A, view only |

Clinical history means current observations, not the event log. Report labels in history and comparison require report read access. The entry-only report workflow retains its existing duplicate-review limitations.

## Response contract

- Anonymous correction requests redirect to login. Authenticated users lacking base permissions receive 403. An authorized lookup under the wrong patient returns 404.
- On a permitted correction GET, a restricted viewer receives 200 with `history=None` and a restriction message. An authorized reviewer receives a scoped Page (25 events per page), possibly empty. The creator is displayed only to reviewers. Revision and archived warnings remain visible.
- POST without change permission is refused before record lookup. Normal CSRF, validation and stale-write checks still apply. Mixed patient links block HTML report detail with 409, even when a search would hide the bad row.
- Event schema, actor attribution, ordering and revision uniqueness are unchanged. Audit access is not required to emit events. Reads are not logged as new RecordAudit events.
