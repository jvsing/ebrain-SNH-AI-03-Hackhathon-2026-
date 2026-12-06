# Contributing to E-BRAIN

This is the engineering workflow of the project. The rules are checked by CI where it is possible
([`pr-standards`](.github/workflows/pr-standards.yml)), so a pull request that breaks them cannot be merged green.
For setup, tests and commands, read the [development guide](docs/development.md) first.

## 1. Branches

| Branch | Responsibility | Receives pull requests from |
|---|---|---|
| `develop` | Active development: new features and bug fixes | feature branches |
| `staging` | Integration testing and pre-production validation | `develop` only |
| `main` | Stable, production-ready code | `staging` only |

```text
feature or fix branch  →  develop  →  staging  →  main  →  production
```

- Every change enters through `develop`. Nothing is committed to `develop`, `staging` or `main` directly.
- A promotion is a pull request (`develop` into `staging`, then `staging` into `main`) that carries a verified state.
- Never force-push and never rewrite history on a permanent branch.
- `main` is the default branch and is what production is built from. **Render deploys `main` when CI passes.**
  A merge into `main` that must not deploy (for example documentation) needs `[skip render]` in the merge commit
  subject. A release to production also needs the owner's approval ([owner manual](docs/frontend-migration/owner-release-manual.md)).
- Merge pull requests with a **merge commit** (not squash, not rebase), so that every commit and pull request number
  stays traceable.
- After a promotion into `main`, bring `staging` and then `develop` up to the same commit with a fast-forward
  (`git switch staging && git merge --ff-only origin/main && git push`). That keeps the three branches level and
  needs no force-push.

### Hotfix

Fix on a `fix/...` branch from `develop`, and promote it through `staging` to `main` like any change. If production
is broken and the owner approves a faster path, say so in the pull request description.

## 2. Naming

### Pull request title

```text
<type>(<scope>): [MVP <number>] <clear description>
```

| Type | Purpose |
|---|---|
| `feat` | New functionality |
| `fix` | Bug fixes |
| `docs` | Documentation |
| `refactor` | Internal code restructuring |
| `test` | Testing and validation |
| `perf` | Performance improvements |
| `ci` | CI/CD changes |
| `build` | Build and dependency changes |
| `chore` | Repository maintenance |
| `security` | Security-specific improvements |
| `style` | Formatting-only changes |

The scope is a short lower-case area such as `memory`, `integration`, `visualization`, `frontend`, `api`,
`security`, `architecture`, `deployment` or `release`. The title must say what the change is for without reading the
description. Do not use internal identifiers, step numbers or "1/6"-style labels in a title.

```text
feat(memory): [MVP 1] Implement deterministic memory engine
fix(memory): [MVP 1] Resolve memory search scope selection
docs(architecture): [MVP 1] Document system architecture
test(security): [MVP 1] Validate tenant isolation
ci(deployment): [MVP 1] Configure production deployment pipeline
```

### Commit message

```text
<type>(<scope>): <description in the imperative, 100 characters at most>
```

Same types and scopes, no `[MVP n]`. Explain the reason in the body when it is not obvious.
Example: `fix(auth): keep the return link through sign-in`. Merge and revert commits are exempt.

### Branch

```text
<type>/<short-description>      feat/memory-search   fix/authentication   docs/system-architecture
```

Lower case, words joined with hyphens, the same types as above. Delete the branch after the merge.

## 3. Pull request description

The [template](.github/pull_request_template.md) is filled in for every pull request, with all nine sections:
**Purpose, What, Why, How, Changes Introduced, Testing & Validation, Impact, Dependencies, Status.**

- Write for a developer who has not seen the conversation behind the change.
- Under *Testing & Validation* list what was actually run and its result, link the CI run, and say what was not
  verified. Never state a result that was not seen.
- A promotion pull request lists the pull requests it carries under *Dependencies*.

## 4. Labels

Every pull request gets one change-type label, the area labels that apply, and its milestone label.
`pr-standards` adds labels from the title and the changed paths; correct them if they are wrong.

| Group | Labels |
|---|---|
| Change type | `enhancement`, `bug`, `documentation`, `testing`, `security`, `performance`, `refactor` |
| Area | `frontend`, `backend`, `database`, `integration`, `infrastructure` |
| Delivery | `ci-cd`, `deployment` |
| Milestone | `mvp-1`, `mvp-2`, `mvp-3` |

Do not use `help wanted`, `good first issue` or `wontfix` on a pull request.

## 5. Ownership, review and approval

- The owner of a change is the assignee. Owner-led pull requests are assigned to `jvsing`
  (`pr-standards` does this for the owner's own pull requests). [`CODEOWNERS`](.github/CODEOWNERS) names the reviewer.
- Every pull request needs the owner's review before it merges. A promotion into `main` also needs the owner's
  explicit approval, because `main` feeds production.
- A comment that says a pull request was reviewed after the fact must say that it is retrospective and what it covered.
  Never post one as if it were an independent review.

## 6. Checks that must pass

| Check | What it proves |
|---|---|
| `checks` | ruff, ruff format, mypy, the API contract, and the whole pytest suite against PostgreSQL 17 |
| `frontend` | The React build, type check, lint, unit tests and the real-browser tests |
| `image` | The Docker image builds and boots at 512 MB and 0.1 CPU |
| `secrets` | gitleaks over the whole history |
| `pr-standards` | Title, description sections, branch name, promotion flow and commit subjects |

Run the same checks before you push ([development guide](docs/development.md#test-and-check)). To try the title and
commit rules locally:

```powershell
python scripts/check_pr_standards.py title "feat(memory): [MVP 1] Add memory search"
python scripts/check_pr_standards.py commits origin/develop..HEAD
```

**Branch protection.** The repository is private on a plan that does not offer branch protection or rulesets (GitHub
answers HTTP 403), so the rules above are enforced by the checks and by discipline, not by GitHub itself. When
protection becomes available, enable on `main`, `staging` and `develop`: require a pull request, require the five
checks above, block force pushes and deletion, and require review from the code owner.

## 7. Where the history is

[docs/development-history.md](docs/development-history.md) lists every MVP 1 pull request in order. Original titles
are kept there.
