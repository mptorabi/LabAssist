# LabAssist Product Requirements

This document combines product goals with historical delivery records. The current baseline is `phase-7b4`; see the [roadmap](roadmap.md) for planned work.

## Delivered through 7B.4

- [Phase 6C](phase-6c/6c7-requirements.md) covers correction, PDF export, voiding, replacement and audit access.
- [Phase 7A](phase-7a/7a8-requirements.md) separates structured review from source text. Earlier storage-only rules below describe intermediate releases, not the current write path.
- [Units](phase-7b/7b1-data-contract.md) and [conversion](phase-7b/7b2-data-contract.md) support reviewed unit evidence and limited Hemoglobin display conversions, not general normalization.
- [References](phase-7b/7b3-data-contract.md) separate laboratory flags from calculated positions. [Trends and export](phase-7b/7b4-data-contract.md) keep recorded data as the PDF default; calculations require explicit selection.

These features do not imply clinical validation, comprehensive catalogue coverage or delivery of the [7C and 7D plans](phase-7-roadmap.md).

## Product goal

Help non-specialist users enter laboratory results easily,
review understandable evidence-based information, and generate
an offline PDF report that helps a clinician review results
and longitudinal history.

The application does not replace clinical judgment.
User-entered data is not independently verified.

## Operating constraints

- Run locally on Windows.
- Work fully offline at runtime.
- Use an English-language interface.
- Use Django and SQLite.
- Use synthetic data during development and testing.
- Keep patient data, secrets and local databases out of Git.

## Main user workflow

1. Create or select a patient profile.
2. Start a laboratory report entry.
3. Enter shared report information once.
4. Select tests individually or through editable panel presets.
5. Enter multiple results in one form.
6. Review and correct entries before saving.
7. View recorded results and longitudinal history.
8. View supported explanations and their limitations.
9. Generate a PDF for clinician review.

## Laboratory test catalogue

Provide an offline, versioned catalogue with searchable names,
abbreviations and aliases.

Planned coverage includes:

- Hematology and differential counts.
- Biochemistry, glucose and lipid testing.
- Kidney and liver testing.
- Electrolytes and minerals.
- Thyroid testing.
- Reproductive hormones and women's and men's reproductive health.
- Pregnancy-related testing.
- Urinalysis, microscopy and timed urine collections.
- Iron studies, vitamins and nutritional markers.
- Coagulation.
- Inflammation, immunology and serology.
- Microbiology and cultures.
- Stool testing and other laboratory categories.

This is a coverage plan, not a claim of complete support.
Catalogue entries must be reviewed before release.

Panel presets are editable selections, not universal definitions.
Users must be able to record tests that are not in the catalogue.

## Data-entry requirements

- Preserve the reported value exactly as entered.
- Support numbers, text, qualitative results and comparison signs.
- Provide structured result formats where a single value is insufficient.
- Preserve reported units and reference ranges.
- Never silently infer a missing unit or reference range.
- Allow reference ranges to include text, not only numeric limits.
- Support relevant specimen information.
- Support relevant context such as fasting status, collection time,
  pregnancy information, menstrual-cycle day and timed collection duration.
- Do not require sensitive context when it is irrelevant.
- Do not assume that all results on one report share a collection date.
- Preserve existing standalone results when introducing report grouping.
- Avoid silently changing historical results when catalogue entries change.

## Phase 7A — Structured results

[7A.1 requirements and delivery sequence](phase-7a/7a1-requirements.md) and
[the proposed data contract](phase-7a/7a1-data-contract.md) define a derived
representation alongside the recorded text and explicit classification.
An inequality is not an exact observation. Ambiguous input must remain
recordable without a guessed value. Neither old records nor their audit events
may be reinterpreted during an upgrade. Phase 7A.1 changes documentation only.

[Phase 7A.2](phase-7a/7a2-requirements.md) adds optional storage only. Existing and newly transcribed results must retain NULL derived fields.

[Phase 7A.3](phase-7a/7a3-requirements.md) supplies an offline V1 parser. It must preserve the transcription, distinguish bounds from exact numbers and report uncertainty without guessing. Only trusted, test-specific profiles may introduce extra shapes or codes.

[Phase 7A.4](phase-7a/7a4-requirements.md) uses the offline base rules for optional single-result previews and grouped review. Show reported text separately. Never store previews, treat them as review authorization, infer clinical meaning or backfill existing records.

[Phase 7A.5](phase-7a/7a5-requirements.md) persists a fresh server derivation alongside the original text during audited entry and source correction. Reject stale confirmations, retain retired structures and roll back the entire submission on failure. Do not reinterpret existing records during metadata edits.

[Phase 7A.6](phase-7a/7a6-requirements.md) separates stored format from recorded classification and plot eligibility. History and Comparison must agree for identical inputs. Preserve legacy plotting rules, reject partial structures and export recorded text and classification without derived payloads or parser metadata.

[Phase 7A.7](phase-7a/7a7-requirements.md) provides a read-only aggregate inventory for active and voided results. An optional `--by-reason` breakdown must reconcile with stored ambiguous, unsupported and conflict counts without identifying records or parsing source text. Preserve legacy source values and classifications without automatic backfill. Composite text remains one parent observation; component storage is deferred.

[Phase 7A.8](phase-7a/7a8-requirements.md) requires cross-workflow regression checks before closing Phase 7A. Verify that preview and save agree, corrections and retirement preserve the audit trail, history and comparison agree on eligible points, and export omits internal interpretation. Rehearse the legacy upgrade on synthetic data and record actual automated and manual outcomes in the [validation record](phase-7a/7a8-validation.md). No production migration or historical reprocessing is introduced.

## Explanations and clinical boundaries

Recording support and interpretation support are separate capabilities.

A result may be recorded, displayed and exported even when no
automated interpretation is available.

Any automated finding must:

- Identify the input data used.
- Identify the rule and its version.
- Provide its evidence source.
- State missing information and limitations.
- Be reviewed and tested before clinical use.

Do not infer a diagnosis from a single result.
Do not equate an in-range result with proof of health.
Do not provide unsupported treatment recommendations.

## Longitudinal review

- Show test dates, values, units and reported reference ranges.
- Keep different patients' results separate.
- Distinguish collection or test dates from data-entry timestamps.
- Do not plot or compare incompatible results as if equivalent.
- Preserve non-numeric results in the history.

## PDF output

Generate PDF files fully offline.

Include:

- Necessary patient identifiers.
- Report generation date.
- Recorded laboratory results and their dates.
- Relevant longitudinal history.
- Clear separation of entered data and automated explanations.
- Sources and rule versions for any automated findings.
- Missing-data notices and limitations.
- A notice that entered data is not independently verified.

The PDF does not replace the original laboratory report.
Users should be warned that exported files contain sensitive data.

## Future import support

Photo or PDF extraction may be added later only if it can run offline.

Extracted values, units, dates and patient associations must be
reviewed and confirmed by the user before saving.

## Historical snapshot — Phase 1

Status is based on the repository reviewed at `42eddba` plus the phase 1 local
foundation changes. This section describes implemented capabilities, not clinical
validation or a claim of complete catalogue coverage.

- Patient records, individual result entry and permission-controlled views.
- Grouped laboratory reports and multi-result entry with review before saving.
- Editable panel selections and searchable active tests/aliases.
- Bundled catalogue definitions, units and additive panel installation commands.
  Catalogue installation remains separate from application startup and code updates.
- Shared report metadata and per-result date overrides.
- Per-patient result lists, per-test history and conservative numeric charts.
- Recorded notes and a single-result recorded-data report page.
- Private local secret initialization, debug disabled by default and loopback hosts.
- English setup/update instructions and a manual backup/restore procedure.

The pre-phase-1 baseline passed 326 Django tests. Current phase validation is
recorded in [phase-1-validation.md](phase-1-validation.md); test counts are not a
fixed requirement or a substitute for clinical/security review.

Not yet implemented or incomplete at Phase 1:

- Complete reviewed catalogue coverage; user-facing entry of uncatalogued tests.
- Full correction/voiding workflows and an audit trail identifying who changed what.
- Historical catalogue snapshots/versioning for recorded results.
- Structured specimen/context capture and complex result formats.
- Evidence-based interpretation, PDF export and photo/PDF extraction.
- Automated backup scheduling and a built-in restore workflow.
- Patient-level access partitioning and a network deployment profile.

## Original milestones after Phase 1 (historical)

1. Validate the phase 1 local setup and backup/restore drill on Windows.
2. Add attributable, auditable corrections to patient and report records.
3. Generate an offline PDF containing recorded results and relevant history.
4. Improve patient search, pagination and browser-level regression coverage.
5. Expand reviewed catalogue coverage, specimen/context and result structures.
6. Add narrowly scoped, evidence-based explanations only with reviewed rules,
   sources, versions, limitations and tests.
