<!--
Title: <type>(<scope>): [MVP <number>] <clear description>
Example: feat(memory): [MVP 1] Add memory search
Types: feat, fix, docs, refactor, test, perf, ci, build, chore, security, style
Target: feature branches go into `develop`. Only `develop` goes into `staging`, and only `staging` goes into `main`.
Replace every comment below. Do not delete a section: the PR standards check needs all nine.
-->

## Purpose

<!-- The objective of this pull request, in one or two sentences. -->

## What

<!-- The functionality, fixes or improvements introduced. -->

## Why

<!-- The problem being addressed and why the change is needed. -->

## How

<!-- The implementation approach and the main technical decisions. -->

## Changes Introduced

<!-- A short list of the important changes in plain language. -->

## Testing & Validation

<!-- The tests actually run and their results. Link the CI run. Say what was NOT verified. Never claim a result you did not see. -->

## Impact

<!-- Effect on users, developers, system behaviour or architecture. Mention migrations, new settings and rollback. -->

## Dependencies

<!-- Related or prerequisite pull requests (#number), or "None". -->

## Status

<!-- Merge and verification status. For a promotion (develop to staging, staging to main), list the pull requests it carries. -->

---

- [ ] The title follows the convention and the branch is named `<type>/<short-description>`
- [ ] Labels: one change type, the affected areas, and `mvp-<number>`
- [ ] Assigned to the owner of the change
- [ ] CI is green (`checks`, `frontend`, `image`, `secrets`, `pr-standards`)
- [ ] Documentation updated, or not needed
- [ ] No secrets, tokens or personal data in the diff
