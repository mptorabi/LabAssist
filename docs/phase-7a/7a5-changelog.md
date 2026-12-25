# Phase 7A.5 — Changelog

Base: `fe751db6ca512bd28b7ca3b8608c944b86b63aec`. Candidate for operator validation, not an acceptance record.

- `core/audit.py`, `core/corrections.py`, `labs/structured_storage.py`: server-owned outcomes, correction validation and full-column updates. The entry guard rejects prefilled structures rather than disabling the trusted writer.
- `labs/submissions.py`, `labs/views.py`, `labs/report_views.py` and the single and grouped entry templates: versioned tokens, structure-bound confirmation, retry and updated save messaging. Pre-upgrade forms must be reopened.
- `labs/history.py`: shared exclusion guard for History and Comparison.
- Tests: added `labs/test_structured_persistence.py`; revised `test_structured_storage`, `test_entry_preview`, `test_report_replacement` and `test_history` in `labs`.
- `README.md`, `docs/product_requirements.md` and the five 7A.5 documents describe the change and validation procedure.

No new migration, dependencies, credentials, patient data, catalog changes or bulk conversion. Existing void/replacement services and schema are reused. No new PDF fields or clinical decisions.
