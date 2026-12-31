# Validation policy

Start every new validation record and PR at **DRAFT — NOT EXECUTED**. A plan, historic count, template or merge is not evidence for a new revision.

- Record base, candidate, date, reviewer, environment, synthetic fixtures, exact command or steps, expected and observed results, exit status where applicable and sanitized evidence.
- Assign each check PASSED, FAILED, BLOCKED or NOT EXECUTED. Use NOT APPLICABLE only with a scope-based reason. Keep automated, manual, migration, recovery, performance and CI results distinct.
- For CI, link the actual run and revision. If no workflow exists, record that fact, not success. Never publish real records, exports, logs, secrets or inventory totals.
- Verify negative permissions and audit behavior. For schema changes test fresh installation and upgrade separately, including historical data preservation and recovery using synthetic fixtures.
- Record failures and reruns separately. Reassess impacted checks after changes. List outstanding risks and the reviewer’s decision; do not approve with required evidence missing or unresolved failures.

Use the [validation template](../templates/validation.md) and [test instructions](testing.md).
