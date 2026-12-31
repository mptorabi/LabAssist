# Phase 7 delivery plan

**Planning only.** 7A and 7B are delivered through `phase-7b4` (PR #26). The next three 7C deliveries and four proposed 7D deliveries are not implemented by this document. Work in dependency order. Agree on contracts and acceptance examples before changing storage.

## 7C — Specimen and temporal context

### 7C.1 — Specimen Identity, Entry & Lifecycle

**Depends on 7B.4.** Move beyond report-level text without losing it. A specimen type is not a physical sample. Model site, method and collection protocol separately. A timed urine protocol does not establish actual duration.

- Design a versioned registry with stable IDs, preferred labels, aliases, original labels, recognition status, active state and reviewed test compatibility. Cover whole blood, serum, plasma, urine including timed collection, stool, CSF, saliva, swabs, other and unknown. Never infer type from a test name.
- Support multiple samples per report, shared samples across rows, standalone results and missing or explicitly unknown samples. Validate patient and report ownership server-side. Retain source and provenance for panel and nonstandard entries. Offer a default for entry only, per-row overrides and final review. Never propagate later default changes silently.
- Revisit the one-test-per-report restriction. Distinguish intentional repeats across samples, times or conditions from accidental rows and replayed submissions. Keep [submission protection](phase-6c/6c3-data-contract.md).
- For changes of type, shared sample or row association, preview affected rows, require confirmation and reason, record actor, time and revisions, reject stale edits and commit atomically. Integrate voiding and replacement without destroying retired links. Preserve existing report fields, audit events and source text. No automatic backfill.

**Accept when:** a synthetic multi-sample report retains intentional repeats and rejects replay, cross-patient links and stale shared edits. Voiding one row leaves other links intact; replacement preserves prior samples. Upgrade from 7B.4 without reinterpretation. History, references and PDF must already use the right row context or show uncertainty, even before 7C.3.

### 7C.2 — Temporal Events & Collection Conditions

**Depends on 7C.1.** Distinguish collection instant, collection start/end, receipt, performance, result reporting, report issue and application recording. Do not require unavailable times.

- Preserve original text, local date, declared calendar and known time zone. Support controlled Gregorian and Jalali input, unknown, date only, timestamp, complete or partial interval and text only. Handle overnight intervals. Never turn a date into midnight.
- Extend temporal checks for pre-birth or future events, reversed intervals, order across rows and report issue, and conflicts after corrections. Separate definite conflicts from insufficient precision. Extend the read-only `summarize_date_conflicts` inventory.
- Capture fasting (yes/no/unknown), duration, relation to meals or reported medication, morning/random/timed collection, actual duration, posture, activity, reported sample quality and notes where relevant. Distinguish laboratory, patient, user, calculated and unknown sources. Keep reported and computed durations even when they disagree.
- Apply [conditional references](phase-7b/7b3-data-contract.md) only with sufficient authorized evidence. Preserve test identity, printed range and laboratory flag. Audit changes to conditions and times.

**Accept when:** date-only and overnight examples retain precision; a reversed known interval is distinguished from uncertain ordering. Missing fasting evidence never selects a non-fasting range. Hidden evidence cannot affect visible calculations or reasons.

### 7C.3 — Context-aware Review & Reporting

**Depends on 7C.1 and 7C.2.** Keep measurement comparability, plot eligibility, reference applicability and export visibility independent. Consider test, structure, unit and authorized conversion, sample type, relevant site, verified method, laboratory, conditions, time precision and missing evidence under reviewed compatibility rules.

- Align History and Comparison filters, specimen, time, fasting and other conditions, differences and exclusion reasons. Preserve legacy rows. Separate incompatible series; retain same-day and coincident observations without averaging, dropping or inventing order. Use stable display order for ties and accessible table alternatives. Preserve recorded values and optional 7B display units.
- Keep offline PDF recorded-only by default. Show authorized row-specific context and relevant history, distinguishing calculations and important differences. Check indirect disclosure via legends, counts and filter options.
- Plan private read-only summaries for absent structure, unknown or incompatible samples, invalid links, incomplete or conflicting times and conditions, and legacy review needs. No identifiers or repair side effects.

**Accept when:** mixed samples stay separate, ties survive, table and plot agree, and PDF matches authorized source data. Measure query growth, indexes and large forms. Verify transactions, concurrency, migrations, historical upgrades, restore, permissions, correction, voiding and replacement. Complete synthetic end-to-end regression and phase records.

## 7D — Longitudinal patient context (proposed)

### 7D.1 — Patient Events, Measurements & Vitals

**After 7C.3.** Model point events and intervals with distinct observation, validity and recording times. Track height, weight, waist and vitals with units, reviewed conversions, trends, repeats, corrections and voids. Preserve previous profile data.

**Accept when:** repeat observations survive and derived BMI identifies eligible source measurements and time policy. Missing or incompatible inputs do not yield a guessed value.

### 7D.2 — Clinical & Physiological History

**After 7D.1.** Capture reported chronic or temporary conditions, relevant surgery and hospitalization, and restricted pregnancy or cycle context where necessary. Preserve source, certainty, start/end precision, active or ended status, conflicts and corrections. Define specific sensitive-data permissions.

**Accept when:** unknown history is not a negative finding, uncertain periods stay explicit and unauthorized users cannot infer sensitive events.

### 7D.3 — Medications & Treatment History

**After 7D.2.** Distinguish prescriptions from reported use. Retain reported and recognized names, supplements, dose, unit, route, frequency, dates, status, last reported use and relationship in time to tests. Audit protected episodes, dose changes, interruptions, stops and restarts.

**Accept when:** distinct episodes and gaps remain visible only to authorized viewers. No prescribing, interaction analysis or causal attribution.

### 7D.4 — Point-in-Time Context & Unified Patient Timeline

**After 7D.1–7D.3.** Resolve age, eligible measurements, conditions and medication periods at test time. Define recency, incomplete evidence and conflict handling. Connect authorized context to reference evaluation, the patient page, event filters, History, Comparison and PDF. Separate current and historical views.

**Accept when:** today's weight never substitutes for missing historical weight, future events cannot change earlier context improperly, and restricted facts stay private across all views and exports. Close Phase 7 with aggregate quality checks, security and performance review, full regression and a consolidated data contract.

## Delivery gates

For every step publish [five phase documents](README.md#templates), preserve permission and audit boundaries, and record actual synthetic validation, upgrade and rollback evidence under the [release policy](development/release-policy.md). Clinical interpretation and automated extraction remain outside Phase 7.
