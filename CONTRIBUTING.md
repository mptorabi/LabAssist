# Contributing to LabAssist

1. Read [security guidance](SECURITY.md) and the [roadmap](docs/roadmap.md). Open a synthetic bug, feature or phase issue; identify the baseline, scope, exclusions and acceptance criteria.
2. Branch from updated `master`: `feature/7c1-specimen-identity`, `fix/history-label` or `docs/repository-consolidation`. Keep commits focused, for example `docs: consolidate repository guidance`. Use English in the repository.
3. For a product phase, complete the [five templates](docs/README.md#templates), link them from the index and update the changelog. Preserve original text, uncertainty, audit history and permission boundaries. Never silently reclassify historical data.
4. Follow [testing instructions](docs/development/testing.md) and the [validation policy](docs/development/validation-policy.md). Use only synthetic data. Check staged paths and `git diff --cached --check` before committing.
5. Open a PR to `master` with scope, evidence, gaps, upgrade and rollback. Follow the [release policy](docs/development/release-policy.md). Never include local settings, patient files or secrets.
