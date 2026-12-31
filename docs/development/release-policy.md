# Release policy

Create a milestone for each product delivery and link its planning issue, implementation PR and outstanding risks. Use the [contribution workflow](../../CONTRIBUTING.md). Do not rename historical branches or tags.

## Before merge

Review the candidate against its recorded base. Confirm scope, permissions, acceptance evidence, upgrade expectations, rollback and documentation. Apply the [validation policy](validation-policy.md). Resolve blockers and check required GitHub checks on the current revision. This policy does not install CI or branch protection.

## After merge

Verify the merged tree on `master`. For an approved product release, create an annotated tag on that exact revision using `phase-7c1` style. Never move an existing release tag. Link the PR, changelog, validation record, known limitations and upgrade path in release notes. A documentation-only merge does not advance the product version. Revert documentation through review; application recovery follows the [upgrade guide](../upgrades.md).
