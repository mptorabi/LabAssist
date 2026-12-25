  # LabAssist

  LabAssist is a local Django/SQLite application for recording laboratory results
  and reviewing patient history on Windows. The interface and documentation are
  in English. Normal application use is offline; initial dependency installation
  requires Internet access or a prepared offline package source.

  **Recorded data is not independently verified. LabAssist does not diagnose,
  recommend treatment, or replace the original laboratory report or clinical judgment.**
  Panel presets are data-entry shortcuts, not clinical recommendations.

  ## Current capabilities

  - Patient records and permission-controlled views.
  - Individual results and grouped laboratory reports with multi-result entry,
    review before saving, panel selection, and per-row dates.
  - Searchable bundled catalogue definitions, aliases, units and panel presets.
  - Recorded values, units and reference ranges preserved without automatic inference.
  - Patient history and comparison of up to four tests, using the same conservative
    [chart eligibility rules](docs/phase-6c/6c1-data-contract.md). A missing chart
    does not mean missing data: check the table for the recorded value and reason.
  - Date checks, submission replay protection and review of similar reports.
  - Attributed corrections, audited result voiding and whole-report replacement.
  - Offline report PDFs with eligible earlier history. Voided values are excluded;
    previously exported files are not updated automatically.
  - Separate [audit access requirements](docs/phase-6c/6c6-data-contract.md).

  Automated evidence-based interpretation, OCR and complete structured microbiology
  results are **not implemented**.
  Catalogue coverage is partial, not a claim of clinical completeness.

  ## Start here

  See [local setup and security](docs/local-setup.md) for the full Windows/PyCharm
  instructions, including existing installations. From the repository root in
  PowerShell, for a **new installation only**:

  ```powershell
  py -3 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
  .\.venv\Scripts\python.exe -m config.local_setup
  .\.venv\Scripts\python.exe manage.py migrate
  .\.venv\Scripts\python.exe manage.py createsuperuser
  .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --insecure
  ```

  Open <http://127.0.0.1:8000/>. This is a **loopback-only local launcher**, not a
  production web server. `--insecure` serves bundled CSS/JavaScript while `DEBUG`
  remains false; it does not enable HTTPS. Never bind this profile to `0.0.0.0` or
  publish it to a network. See the setup guide for limitations.

  Phase 6C.1 was validated with Python 3.11.16. Django's supported Python
  versions still apply; `requirements.txt` currently permits Django 5.2.x rather
  than locking an exact dependency environment.

  A new database is empty. Installing bundled catalogue data is a separate,
  explicit database operation, **not part of these startup or update steps**.
  Read the [catalogue guide](docs/catalog/USER-CATALOG.md), review command help,
  and use a disposable database before considering an installation on real data.

  ## Development checks

  Initialize a private local key first. For the full suite, install the test
  dependencies from a trusted source if not already present. Then run:

  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
  .\.venv\Scripts\python.exe manage.py check
  .\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
  .\.venv\Scripts\python.exe manage.py migrate --check
  .\.venv\Scripts\python.exe manage.py test labs.test_consolidation -v 2
  .\.venv\Scripts\python.exe manage.py test
  ```

  Django tests use a separate test database. Use synthetic fixtures only. Do not
  supply patient databases to test tools. See the [6C.1 validation report](docs/phase-6c/6c1-validation.md)
  for the tested environment and results rather than treating a test count as a
  permanent product requirement.

  ## Documentation

  - [Local setup, secrets and safe updates](docs/local-setup.md)
  - [Backup and restore](docs/backup-restore.md)
  - [Product requirements and phase 1 status](docs/product_requirements.md)
  - [Phase 6C overview and consolidation requirements](docs/phase-6c/6c7-requirements.md)
  - [Report integrity and recovery guidance](docs/phase-6c/6c7-data-contract.md)
  - [Phase 7A.1 structured result architecture](docs/phase-7a/7a1-requirements.md) (design only; no parser or schema change)
  - [Phase 7A.2 structured result storage](docs/phase-7a/7a2-requirements.md) (migration 0014; no parsing or backfill)
  - [Phase 7A.3 structured result parser](docs/phase-7a/7a3-requirements.md) (offline V1 API and synthetic tests)
  - [Phase 7A.4 entry previews](docs/phase-7a/7a4-requirements.md) ([validation](docs/phase-7a/7a4-validation.md)). Use **Preview structure** on a single result or **Review results** on a report. Check the original transcription before saving. Previews are neither stored nor clinical interpretations.
  - [Phase 7A.5 structured persistence](docs/phase-7a/7a5-requirements.md) ([validation](docs/phase-7a/7a5-validation.md)). Saving derives a separate structure or uncertainty status from the original entry. Reopen any pre-upgrade forms. Existing results are not bulk converted.
  - [Phase 7A.6 mixed result review](docs/phase-7a/7a6-requirements.md) ([validation](docs/phase-7a/7a6-validation.md)). History and Comparison separate recorded values, classifications, stored formats and chart decisions. PDF exports omit derived formats.
  - [Catalogue user guide](docs/catalog/USER-CATALOG.md)
  - [Phase 1 change and validation report](docs/phase-1-validation.md)

  ## Sensitive data

  Never commit patient records, screenshots containing identifiers, databases,
  exports, backups or secrets. `.gitignore` is only a guardrail: it does not encrypt
  files or remove files already tracked by Git. Git/GitHub is a source-code backup,
  **not** a patient-data backup. Protect the computer, local account, disks and
  backup storage; SQLite files are not encrypted by this application.
