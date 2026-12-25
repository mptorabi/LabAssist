# Phase 7A.4 — Entry preview validation

Recorded 2026-12-25 · Base `82d3065b6709daa8078bd616214e73d723f3e2e9` · Proposed branch `phase-7a4-entry-previews`

**Result: PASS in the preparation environment.** The previously started regression run finished successfully. Its completed log and exit status were inspected during packaging. No tests were rerun at packaging time. Only documentation changed after that run.

| Recorded check | Result |
| --- | --- |
| `python manage.py check` | PASS — no issues, none silenced |
| `python manage.py makemigrations --check --dry-run` | PASS — no changes detected |
| `python manage.py test labs.test_entry_preview labs.test_consolidation.ConsolidationTests.test_pdf_omits_earlier_retired_value_but_keeps_active_history` | PASS — 7 tests in 3.458 s: six preview tests and one existing PDF regression |
| `python manage.py test -v 2` | PASS — 564 tests in 90.141 s, OK, exit code 0. Includes the focused tests; do not add the counts. |

## Coverage and limits

The six preview tests cover bound display, raw Persian digits and spaces, edit and replay, uncertainty and HTML escaping, invalid input, multiple actions, blank report rows, matching single/grouped output, recalculation and rejection of supplied structured values. The tests check for no record, audit or receipt creation on preview and unprocessed storage on save.

The successful run used Python 3.11.16, Django 5.2.20, SQLite, uharfbuzz 0.55.0, fpdf2 2.8.8 and pypdf 6.21.4. Native libraries were loaded outside the non-executable temporary mount. A separate dependency installation attempt stopped on a hash mismatch. The successful run used available packages, not a verified clean install of the pinned PDF stack (fpdf2 2.8.7 and pypdf 7.0.0). No dependency files changed. Do not bypass package integrity checks.

## Before merge

Confirm the proposed revision in the repository's requirements-test.txt environment. No successful browser run or operator-side Windows run is claimed here. With synthetic records, preview a numeric bound, return to edit and compare the original text. Review an exact result beside a blank row, edit to a bound and review again. Check that no record appears before explicit save and only the original transcription appears in history afterward. See the [contract](7a4-data-contract.md) for examples.

This is a development validation record, not a deployment certification.
