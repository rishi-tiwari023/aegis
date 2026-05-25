# Branch Protection Rules

To ensure code quality and prevent accidental breakage in the `main` branch, the following branch protection rules **have been implemented** in the GitHub repository settings.

## Rules for `main` branch

1.  **Require pull request reviews before merging**:
    *   Required approving reviews: `1`
    *   Dismiss stale pull request approvals when new commits are pushed: `Checked`
    *   Require review from Code Owners (if applicable): `Checked`

2.  **Require status checks to pass before merging**:
    *   Require branches to be up to date before merging: `Checked`
    *   Status checks that are required:
        *   `lint-and-test` (from GitHub Actions)

3.  **Do not allow bypassing the above settings**:
    *   Applies to administrators as well.
