# Upgrading LabAssist

This documentation update on top of `phase-7b4` needs **no application or database operation**. For a fresh installation use [local setup](local-setup.md).

## Before changing application versions

Each heading describes **one step** to the next release, using that target's source and a fully migrated starting version. Do not use an intermediate plan as the expected plan for a direct jump. If unsure of the starting schema, stop and inspect the migration history. For older releases review their [phase records](README.md) first.

Close forms and stop all writers. Record the code revision, preserve local configuration and key, and verify [backup and restore](backup-restore.md). Rehearse on an isolated synthetic database at the starting schema. After switching code, use the configured virtual environment:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --plan
```

Stop on failure, drift or unexpected operations. Never create migrations, reinstall the catalogue or backfill results as an upgrade shortcut. After each step run `manage.py migrate --check`, review historical rows and start a fresh confirmation. If a schema change fails, stop writes, retain the failed copy and restore matching code and verified backup together. Account for later writes separately; reverse migrations may destroy data.

## Upgrade from 7A.8

Target 7B.1: expect only `labs.0015_unit_review`. After verifying the plan, run `.\.venv\Scripts\python.exe manage.py migrate`. Existing results remain unreviewed. Check the [7B.1 acceptance record](phase-7b/7b1-validation.md).

## Upgrade from 7B.1

Target 7B.2: expect no operations. Verify [conversion previews](phase-7b/7b2-validation.md) without changing stored data. For rollback, return to the matching prior code with writers stopped.

## Upgrade from 7B.2

Target 7B.3: stop the local server, [back up your database](backup-restore.md) and follow the [safe update instructions](local-setup.md). Keep the existing local key and database. After updating the code, run these commands from the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate --plan
```

For a fully migrated 7B.2 database, expect only `labs.0016_reference_review`. Stop if the plan differs. Rehearse on an isolated copy first. Only then continue:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py summarize_references
```

Stop on unexpected migrations. Do not generate migrations or reinstall the catalogue. Close old forms and reopen after upgrade. Older results remain unreviewed. `summarize_references` reports [private aggregate counts](phase-7b/7b3-data-contract.md#inventory) without updating results. To roll back, restore matching code and the pre-upgrade backup together; reversing the migration drops the new fields. `summarize_units` is an optional read-only operator command; keep even aggregate counts private. See the [unit contract](phase-7b/7b1-data-contract.md) for output semantics. See [inventory instructions](review-and-inventory.md).

## Upgrade from 7B.3

Target 7B.4: stop the server, [back up and rehearse restoration](backup-restore.md) and keep the existing private key. A fully migrated 7B.3 database requires **no migrations**, catalogue reinstall or backfill. After updating the source, run:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --plan
.\.venv\Scripts\python.exe manage.py migrate --check
```

Stop on any pending operations. Verify [acceptance](phase-7b/7b4-validation.md) in an isolated installation. To roll back a code-only update, stop the server and return to the matching source revision. Never overwrite newer records with an old backup.
