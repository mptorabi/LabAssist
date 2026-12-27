# Phase 7A.8 — Design decisions

## Exercise real boundaries, not a second implementation

Reuse synthetic setup and form helpers without inheriting whole test classes. Use the Django client for proof, replay, permission changes, chart pages, PDF and replacement. Use the audited services for controlled corrections and voids. Check explicit expected values alongside parser agreement so a shared parser error cannot silently redefine the bound example. Direct ORM inserts model pre-existing unprocessed observations only where needed.

## Keep migration evidence independent of current models

Extend the existing migration rehearsal instead of creating a new migration. Historical models at `labs.0013` and `labs.0014` compare complete rows including a repeated-key source, report metadata and audit snapshots. SQLite integrity and foreign-key checks run on the disposable test database. Restore migration leaf nodes in `finally`. Never downgrade an operator database for this exercise.

## Test state changes across requests

A permission removed after viewing audit must take effect on the next request. Voiding a row between replacement review and confirmation must reject the stale submission without consuming a receipt. Review again against the new state. This is a deterministic stale-state regression, not a load or simultaneous-writer benchmark.

## Release boundary

No new parser profile, database write path, repair task or dependency. A passing test suite alone does not demonstrate browser behavior or safe local deployment. Manual verification uses isolated synthetic data. Any unexpected result blocks sign-off until investigated and rechecked.
