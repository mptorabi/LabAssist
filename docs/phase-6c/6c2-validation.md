# Phase 6C.2 — Validation

Use a disposable checkout and synthetic data. Install requirements-test.txt. The distribution's run_6c2.py selects in-memory SQLite before Django initialization. From the checkout run it with check, temporal and all. Expect no pending model changes. The focused suite is part of the full suite, not additive.

For a browser check use demo, sign in with the printed credentials and enter a synthetic result for the demo patient. Reject 1999-12-31 and accept 2000-01-01. For grouped entry, try a row after issue and confirm that no partial report is created. Stop the process to discard the demo.
