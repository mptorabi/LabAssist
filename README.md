# LabAssist — Phase 7B.4

**Unified Comparison, Trends & Reporting**

LabAssist is an offline-first Windows application for recording laboratory results and reviewing patient history. It uses Django and SQLite. The interface and documentation are in English.

**New:** in History or Comparison, choose a display unit to review eligible Hemoglobin results together. For example, `142 g/L` displays as `14.2 g/dL` without modifying the source. Check the table for exclusions, reported ranges, flags and calculated positions. Return to **As recorded** to remove the conversion. On a current report, choose the recorded-data PDF or explicitly request a PDF with calculations. See [scope and limitations](docs/phase-7b/7b4-data-contract.md).

**Reference ranges:** enter the reported reference range and optional laboratory flag separately. Preview the calculated position, selected range and reason before saving. For example, a numeric Hemoglobin result of `14 g/dL` satisfies `12-16` but not `<14`. The calculated position is not a diagnosis and never replaces the printed flag. See [supported syntax and limits](docs/phase-7b/7b3-data-contract.md).

**Unit conversion:** open an eligible numeric Hemoglobin (`CBC_HGB`) result, select `g/L` or `g/dL` as the destination and choose **Preview conversion**. Expand **Calculation and source** for the exact product and rule. **Show original only** clears the preview. The reported value, unit and reference range remain unchanged. The single-result preview does not change trend settings or backfill history.

[Upgrade from 7B.3](#upgrade-from-7b3) · [New installation](#new-installation) · [Run the inventory](#run-the-inventory) · [Validation](#validation) · [Phase documents](#phase-documents)

> LabAssist does not independently verify recorded data, diagnose conditions or recommend treatment. It does not replace the original report or clinical judgment. Panel presets are entry shortcuts, not clinical recommendations.

## Upgrade from 7B.3

Stop the server, [back up and rehearse restoration](docs/backup-restore.md) and keep the existing private key. A fully migrated 7B.3 database requires **no migrations**, catalogue reinstall or backfill. After updating the source, run:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --plan
.\.venv\Scripts\python.exe manage.py migrate --check
```

Stop on any pending operations. Verify [acceptance](docs/phase-7b/7b4-validation.md) in an isolated installation. To roll back a code-only update, stop the server and return to the matching source revision. Never overwrite newer records with an old backup.

## Upgrade from 7B.2

Stop the local server, [back up your database](docs/backup-restore.md) and follow the [safe update instructions](docs/local-setup.md). Keep the existing local key and database. After updating the code, run these commands from the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate --plan
# Fully migrated 7B.2: expect only labs.0016_reference_review.
# Stop if the plan differs. Rehearse on an isolated copy first.
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py summarize_references
```

Stop on unexpected migrations. Do not generate migrations or reinstall the catalogue. Close old forms and reopen after upgrade. Older results remain unreviewed. `summarize_references` reports [private aggregate counts](docs/phase-7b/7b3-data-contract.md#inventory) without updating results. To roll back, restore matching code and the pre-upgrade backup together; reversing the migration drops the new fields. `summarize_units` is an optional read-only operator command; keep even aggregate counts private. See the [unit contract](docs/phase-7b/7b1-data-contract.md) for output semantics. The inventory below concerns 7A value structures only.

## Run the inventory

Use a configured machine with authorized local database access. Both commands scan all results and write aggregate JSON to the console. For large datasets use a protected offline copy. Do not publish real counts, even without patient names.

```powershell
# State totals for active and voided results
.\.venv\Scripts\python.exe manage.py summarize_result_structure

# Same totals plus stored V1 reason codes for each group
.\.venv\Scripts\python.exe manage.py summarize_result_structure --by-reason
```

The inventory reads stored structure fields, classification and void status in batches. It does not parse original result text, save records, increment revisions or create audit entries. A failed scan is not a partial report.

### Read the output

`active` and `voided` are independent groups. Each observation contributes to exactly one of these states within its group:

| State | Meaning |
| --- | --- |
| `unprocessed` | No structure is stored. This does not establish the age of the result. |
| `parsed` | A valid interpretation is stored. It need not be numeric or eligible for plotting. |
| `ambiguous` | The stored interpretation requires context or has multiple matches. |
| `unsupported` | The stored reason indicates a limit of the supported format. |
| `conflict` | The stored interpretation conflicts with the classification or profile. |
| `invalid` | The stored fields fail V1 validation. This is not a judgment about the original result. |

For **each** group, check:

```text
total = unprocessed + parsed + ambiguous + unsupported + conflict + invalid
```

`unclassified` counts missing recorded classifications across states. `declared_composite` counts only valid `unsupported` records explicitly marked `composite`. Neither is an extra observation.

With `--by-reason`, the counts under `reasons.ambiguous`, `reasons.unsupported` and `reasons.conflict` each sum to their corresponding state. `reasons.unsupported.composite` equals `declared_composite`. Compare both commands only on unchanged data.

## Historical and multi-component results

The original transcription, recorded classification and stored interpretation are different facts. For example, a historical result can be `Not classified`, have `No stored structure` and still display its original value. Empty notes display `Not recorded` in a separate column.

History shows **Test date → Result → Unit → Reported reference range → Classification → Stored format → Notes → Plot eligibility**. History and Comparison use the same eligibility rules. A result without structure follows the legacy rules. With structure, only a valid exact number matching the recorded decimal can qualify. Thresholds and intervals are not plotted as points. PDFs omit derived formats.

Text such as `A:1; A:2` stays one observation. Neither duplicate labels nor punctuation trigger splitting. Correction, voiding and report replacement operate on the parent result. Replacement retires the previous observation without turning it into multiple records.

The [component design](docs/phase-7a/7a7-design-decisions.md) describes how a future implementation could preserve ordering, duplicate labels and original values. This phase creates no child records and provides no automatic repair or backfill command.

## New installation

See [local setup and security](docs/local-setup.md) for Windows and PyCharm requirements. Use a Python version supported by Django 5.2.x. Initial dependency installation requires internet access or a prepared offline package source. For a **new installation only**, run in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m config.local_setup
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --insecure
```

Open <http://127.0.0.1:8000/>. This is a loopback-only launcher, not a production server. `--insecure` serves local static files with `DEBUG` off; it does not provide HTTPS. Never bind this profile to `0.0.0.0` or expose it to a network.

A new database is empty. Installing the bundled catalogue is a separate database operation. Review the [catalogue guide](docs/catalog/USER-CATALOG.md) and command help, then try a disposable database first.

## Application capabilities

- Permission-controlled patient records and [separate audit access](docs/phase-6c/6c6-data-contract.md).
- Individual results and grouped reports with previews, panel presets and per-row dates. Search catalogue definitions, aliases and units.
- Preserve reported values, units and reference ranges. Compare up to four tests using [chart eligibility rules](docs/phase-6c/6c1-data-contract.md) and the [structured review requirements](docs/phase-7a/7a6-requirements.md).
- Date checks, submission replay protection, review of similar reports, attributed corrections, audited voiding and whole-report replacement.
- Offline report PDFs with eligible earlier history. Voided values are excluded. Previous exports are not updated automatically.

Catalogue coverage is partial. OCR, automated clinical interpretation and complete structured microbiology results are not implemented.

## Validation

Initialize a private local key first. Django tests use a separate test database. Use only synthetic fixtures and never supply patient databases to test tools.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test patients.tests.PatientLabHistoryViewTests.test_history_displays_placeholder_for_empty_notes -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_legacy_review labs.test_report_replacement patients.tests.PatientLabHistoryViewTests labs.test_history -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_trends -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_references labs.test_reference_migration -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_unit_conversion -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_units labs.test_unit_migration -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_structured_consolidation -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_structured_migration -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_consolidation -v 2
.\.venv\Scripts\python.exe manage.py test
```

These commands are instructions, not evidence of a passing run. Record actual outcomes in the [7B.4 validation record](docs/phase-7b/7b4-validation.md). Resolve failures and verify manual acceptance before merging. Do not include real inventory output.

## Phase documents

### Current phase — 7B.4

[Requirements](docs/phase-7b/7b4-requirements.md) · [Data contract](docs/phase-7b/7b4-data-contract.md) · [Design](docs/phase-7b/7b4-design-decisions.md) · [Changelog](docs/phase-7b/7b4-changelog.md) · [Validation](docs/phase-7b/7b4-validation.md)

### Reference ranges — 7B.3

[Requirements](docs/phase-7b/7b3-requirements.md) · [Data contract](docs/phase-7b/7b3-data-contract.md) · [Design](docs/phase-7b/7b3-design-decisions.md) · [Changelog](docs/phase-7b/7b3-changelog.md) · [Validation](docs/phase-7b/7b3-validation.md)

### Unit conversion — 7B.2

[Requirements](docs/phase-7b/7b2-requirements.md) · [Data contract](docs/phase-7b/7b2-data-contract.md) · [Design](docs/phase-7b/7b2-design-decisions.md) · [Changelog](docs/phase-7b/7b2-changelog.md) · [Validation](docs/phase-7b/7b2-validation.md)

### Unit management — 7B.1

[Requirements](docs/phase-7b/7b1-requirements.md) · [Data contract](docs/phase-7b/7b1-data-contract.md) · [Design](docs/phase-7b/7b1-design-decisions.md) · [Changelog](docs/phase-7b/7b1-changelog.md) · [Validation](docs/phase-7b/7b1-validation.md)

### Structured results — 7A.8

- [Scope and regression coverage](docs/phase-7a/7a8-requirements.md)
- [Cross-workflow data contract](docs/phase-7a/7a8-data-contract.md)
- [Design decisions](docs/phase-7a/7a8-design-decisions.md)
- [Changelog](docs/phase-7a/7a8-changelog.md)
- [Operator validation](docs/phase-7a/7a8-validation.md)

### Legacy compatibility — 7A.7

- [Requirements and scope](docs/phase-7a/7a7-requirements.md)
- [Inventory data contract](docs/phase-7a/7a7-data-contract.md)
- [Legacy reprocessing safeguards and component design](docs/phase-7a/7a7-design-decisions.md)
- [Changelog](docs/phase-7a/7a7-changelog.md)
- [Operator validation](docs/phase-7a/7a7-validation.md)

### Earlier work and project references

- [Product requirements](docs/product_requirements.md) · [Phase 1 validation](docs/phase-1-validation.md)
- [6C consolidation](docs/phase-6c/6c7-requirements.md) · [Report integrity and recovery](docs/phase-6c/6c7-data-contract.md) · [6C.1 validation](docs/phase-6c/6c1-validation.md)
- [7A.1 Architecture](docs/phase-7a/7a1-requirements.md) · [7A.2 Storage](docs/phase-7a/7a2-requirements.md) · [7A.3 Parser](docs/phase-7a/7a3-requirements.md)
- [7A.4 Entry previews](docs/phase-7a/7a4-requirements.md) · [Validation](docs/phase-7a/7a4-validation.md)
- [7A.5 Structured persistence](docs/phase-7a/7a5-requirements.md) · [Validation](docs/phase-7a/7a5-validation.md)
- [7A.6 History, comparison, charts and PDF](docs/phase-7a/7a6-requirements.md) · [Validation](docs/phase-7a/7a6-validation.md)

## Sensitive data

Never commit patient records, screenshots containing identifiers, databases, exports, backups or secrets. `.gitignore` does not encrypt files or remove tracked content. GitHub is a source-code backup, not a patient-data backup. Protect the computer, local account, disks and backup storage. LabAssist does not encrypt SQLite files.
