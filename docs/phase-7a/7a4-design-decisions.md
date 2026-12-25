# Phase 7A.4 — Design decisions

- **One server-side implementation.** Both forms use the same adapter and escaped template. No JavaScript grammar, remote service or client-selected profile is needed.
- **Preview is optional.** A single form without an action retains legacy direct-save behavior. Unknown or multiple actions do not authorize a write. A preview warning is not a new clinical or validation rule.
- **Keep review separate from persistence.** Grouped review decorates copies, not the source rows used by the writer or confirmation proof. An edit can invalidate an earlier display. The next preview is derived again from the submitted source.
- **Preserve transcription.** Show the original text even when the display normalizes digits or removes numeric trailing zeros. Never substitute a bound for an exact measurement.
- **Defer structured writes.** The 7A.2 storage boundary remains in place. A later phase must cover all writers before enabling persistence. There is no schema rollback for 7A.4; reverting the application change does not undo any explicitly saved source records.
