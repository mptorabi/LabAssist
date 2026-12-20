# Phase 6C.6 — Design decisions and review findings

## Boundaries reviewed

- The shared correction page previously loaded snapshots for ordinary clinical readers. Historical data can include superseded identifiers, reasons and staff usernames. Gate the query and the creator field separately from editability; do not hide sensitive markup with CSS.
- Linked result snapshots may identify reports and contain replacement reasons. Require report visibility for those events, not for ordinary result status. Clinical admin exposes creator relationships and may combine linked and unlinked records; apply the stricter scope to the entire result admin. Override Django's default view-or-change fallback through explicit view permission and disabled change permission.
- The create/correct services formerly checked only add/change. Reuse the web prerequisites in `core/access.py`. Keep entry-only report submission distinct from browsing previous reports. Void and replacement continue to check their own operation permissions and retain their existing transactional behavior.
- HTML report detail now refuses inconsistent result ownership rather than exposing a foreign row or silently presenting a partial report. The PDF endpoint already rejects inconsistent links. Investigate a 409 against the source in a controlled environment; the application does not repair links here.
- `never_cache` adds no-store guidance on returned clinical responses. It cannot recall exported PDFs, screenshots or previously cached content. Close old sessions and review downloaded files separately.

## Deployment and limitations

Review effective grants before rollout, especially broad groups already holding `core.view_recordaudit`. Remove unnecessary grants at their source. Only grant A to approved reviewers with the minimum clinical scope. Do not grant staff or superuser to enable web review. Use a fresh request after changing permissions.

This remains global model-level authorization, not care-team or per-patient assignment. URL ownership checks enforce consistency, not individual patient entitlements. Staff who manage users/groups are privileged administrators. ORM writes, shell access, database files and backups remain outside web enforcement. RecordAudit is application history, not an immutable ledger, an access log or a compliance certification.
