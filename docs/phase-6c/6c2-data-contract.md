# Phase 6C.2 — Data contract

Birth and report issue dates are nullable. Each saved test requires a date. A nonempty batch row uses its explicit date or the supplied default. No other fallback is permitted. Collection and receipt strings remain opaque. Context dates require corresponding values, may equal birth, and must not be future dates.

`summarize_date_conflicts` emits counts by model, never identifiers. Test/issue conflicts count against results. A record violating several checks counts once in its model. This read-only command does not repair records or create audit entries.
