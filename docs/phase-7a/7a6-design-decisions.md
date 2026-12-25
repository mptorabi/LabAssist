# Phase 7A.6 — Design decisions

1. **One decision path.** Both pages use the same grouping callback and observation partial. Format is not a grouping dimension: an eligible legacy decimal and a matching exact observation may form one chart.
2. **Read stored state, not current rules.** Validate V1 shape, then compare canonical exact numbers against eligible raw decimals using Decimal equality. Do not derive a new outcome on read. Non-exact formats describe stored state, not proof that the original parser was correct.
3. **Separate format from eligibility.** Existing exclusion precedence is retained. For example, a threshold can fail the raw grammar before the structure veto. The public label still explains the recorded shape. Never infer points from thresholds, midpoints or ordinal ranks.
4. **Minimize PDF exposure.** Defer structured columns in both querysets. Rendering must not lazy-load them after the snapshot transaction. This is a data minimization measure, not an authorization boundary. Keep the existing permission and patient-link checks.
5. **Rollback.** Revert the reviewed change set and restart the application. No schema downgrade or record rewrite is required. Legacy review remains a separate 7A.7 decision.
