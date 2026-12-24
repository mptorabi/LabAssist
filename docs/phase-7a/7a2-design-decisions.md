# Phase 7A.2 — Design decisions

1. Keep `structured_schema_v1.py` frozen because migration 0014 imports its field and constraint factories. Introduce a new module and migration for future schema changes.
2. Use text instead of SQLite numeric affinity to preserve exact digits. Validate types before Django field coercion. Compare endpoints with Decimal, not lexical ordering.
3. The database check enforces the state machine with explicit NULL tests to avoid SQL UNKNOWN accepting partial rows. `full_clean()` additionally enforces canonical values, lengths, key syntax and classification. Plain `save()`, bulk updates and SQL do not run full model validation; they are not supported production derivation paths.
4. Reject supplied structures in audited creation. For populated rows refuse changes to value or classification inside the revision transaction; allow notes-only corrections and retain structures in void snapshots. Existing audit events are not rewritten.
5. A later writer must resolve trusted profiles, validate code membership and derive from the source atomically before enabling population. Synthetic storage fixtures do not authorize live writes. No read path consumes the new columns for interpretation.
