# Security and privacy

LabAssist targets a private, loopback-only Windows installation. It is not a network deployment profile. Restrict device, database, secret, backup and PDF access. LabAssist does not encrypt SQLite files. Never commit records, identifying screenshots, exports, backups or secrets. `.gitignore` does not remove tracked content or encrypt files. GitHub is not a patient-data backup. See [local setup](docs/local-setup.md) and [recovery](docs/backup-restore.md).

## Reporting a concern

Do not post vulnerabilities, patient details, logs, database files, keys, screenshots or private aggregate counts in public issues or PRs. Use GitHub’s private vulnerability reporting option **if enabled**. Otherwise request a private channel from the maintainer without disclosing details. No public fallback for sensitive evidence is authorized.

Send the affected revision, impact, expected access boundary and a minimal synthetic reproduction privately. If exposure is suspected, restrict access, preserve evidence privately and coordinate containment and recovery with the responsible operator. Removing a public file does not revoke an exposed secret.
