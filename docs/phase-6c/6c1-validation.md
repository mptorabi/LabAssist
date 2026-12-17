# 6C.1 · Validation record

**Base:** `2d7c2c71ba03dac8f6e52db9e8294253d4e8a5e3` (6B). Synthetic records only.
No operational database, private credentials, remote publication or Windows
installation was required for this validation.

## Automated results

Linux, Python 3.11.16, Django 5.2.20, SQLite 3.40.1, fpdf2 2.8.7,
uharfbuzz 0.55.0, pypdf 7.0.0. Django used an isolated in-memory test database.

| Check | Observed result |
| --- | --- |
| Initial cross-view cases against 6B | 14 run, 10 failed, 4 passed |
| Expanded `patients.test_plot_consistency` | 17 passed |
| `manage.py check` | No issues |
| `manage.py makemigrations --check --dry-run` | No model changes detected |
| `manage.py test --noinput` | 443 passed, including acceptance tests |

The original failures included mixed contexts, classification handling, report
link inconsistencies and label visibility. The cross-view tests compare point
identities, ordering, omitted rows, reasons and chart anchors. They also check
an existing audit event and source snapshots before and after reads, correction
behavior, escaping, report permissions and query count with mocked auth. A
separate History regression exercises 255-character decimal inputs. Older tests
now use explicit numeric fixtures where a plot is expected. The 17 cases are
part of the full suite, not an additional 17 on top of 443.

## Reproduce in a disposable source checkout

Use a prepared environment with `requirements-test.txt` and no patient data.
Initialize a fresh key **only for the disposable checkout** if needed. Use its
Python interpreter for the commands below.

```text
python -m config.local_setup
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test patients.test_plot_consistency --noinput
python manage.py test --noinput
git diff --cached --check
```

A dry run checks model drift; it does not establish whether an existing user
database has unapplied migrations. Do not migrate a live database for this phase.

## Browser checks

Headless Chromium 153.0.8010.12 via Playwright on Linux, 1366×850 and 375×850.
The delivery-only demo ran on loopback with SQLite in memory. Requests outside
the demo origin were blocked. Both roles signed in through the local login form.
For each role and viewport, History and Comparison passed these assertions:

- Eight table rows, two SVG charts, four points with matching point titles across
  pages, four exclusion reasons, four working chart references and literal `<0.01`.
- `reviewer` saw both specimen names and the laboratory. `limited` did not have
  these labels in the HTML. Both saw the same chart counts.
- Expandable guidance, anchor navigation, a History result link, scoped scrolling
  and no page-wide horizontal overflow. No page exceptions, HTTP errors or
  off-origin requests were observed in this scenario.
- Selecting 2025-01-03 through 2025-01-04 left two rows in different groups and
  no chart in Comparison. The minimum-count reason was shown.

To reproduce manually, run the distribution's `demo_6c1.py` from the updated
checkout with the project interpreter. Use the two printed URLs and disposable
password. Check the roles in separate private sessions. Stop with Ctrl+C. Demo
schema creation is in memory only, never a deployment migration.

## Limits

The Windows PowerShell steps, native Windows browsers, the user's environment,
backup restore drill and GitHub workflow require local verification. The browser
checks are not a complete accessibility, security or performance audit. PDF
regression coverage is automated; no new manual PDF review was performed. No
clinical equivalence, diagnostic accuracy or real-world data quality was tested.
