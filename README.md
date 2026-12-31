# LabAssist

LabAssist is a local Windows application for recording laboratory reports, reviewing patient history and generating offline PDFs. It uses Django and SQLite, with an English interface and no runtime internet requirement.

**Delivered baseline:** [Phase 7B.4](docs/phase-7b/7b4-data-contract.md) · [Documentation](docs/README.md) · [Roadmap](docs/roadmap.md) · [Changelog](CHANGELOG.md)

## Get started

- **New installation:** follow [Windows setup](docs/local-setup.md). Use loopback only. Initial dependencies require internet access or a prepared offline source. [Catalogue installation](docs/catalog/USER-CATALOG.md) is separate.
- **Existing installation:** read [backup and recovery](docs/backup-restore.md) before selecting an [upgrade path](docs/upgrades.md). Do not reinitialize local secrets.
- **Review results:** see [display units, references, legacy results and inventory](docs/review-and-inventory.md).

## Application capabilities

- Permission-controlled patient records and [separate audit access](docs/phase-6c/6c6-data-contract.md).
- Individual results and grouped reports with previews, panel presets and per-row dates. Search catalogue definitions, aliases and units.
- Preserve reported values, units and reference ranges. Compare up to four tests using [chart eligibility rules](docs/phase-6c/6c1-data-contract.md) and the [structured review requirements](docs/phase-7a/7a6-requirements.md).
- Date checks, submission replay protection, review of similar reports, attributed corrections, audited voiding and whole-report replacement.
- Offline report PDFs with eligible earlier history. Voided values are excluded. Previous exports are not updated automatically.

Catalogue coverage is partial. OCR, automated clinical interpretation and complete structured microbiology results are not implemented.

LabAssist does not verify transcriptions, diagnose conditions or recommend treatment. Presets are entry shortcuts. Keep the original report and protect exports as sensitive records.

## Validation

Follow the [PowerShell checks and focused test commands](docs/development/testing.md) on synthetic data only. A command list is not a test result. See the [validation policy](docs/development/validation-policy.md).

## Contributing

Read [contribution guidelines](CONTRIBUTING.md) and [security guidance](SECURITY.md) before opening an issue or pull request.
