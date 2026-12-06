"""Repository standards for pull requests, commits and branches (see CONTRIBUTING.md).

Used by `.github/workflows/pr-standards.yml`. Each check exits with 1 and a plain message when the rule is broken.

    python scripts/check_pr_standards.py title "feat(memory): [MVP 1] Add memory search"
    python scripts/check_pr_standards.py branch feat/memory-search
    python scripts/check_pr_standards.py flow develop feat/memory-search
    python scripts/check_pr_standards.py commits origin/develop..HEAD
    python scripts/check_pr_standards.py body "<description text>"
    python scripts/check_pr_standards.py labels "<title>" changed-files.txt   # prints the labels to add
"""

from __future__ import annotations

import re
import subprocess
import sys

TYPES = ("feat", "fix", "docs", "refactor", "test", "perf", "ci", "build", "chore", "security", "style")
_TYPE = "|".join(TYPES)

TITLE = re.compile(
    rf"^(?P<type>{_TYPE})\((?P<scope>[a-z0-9]+(?:-[a-z0-9]+)*)\): \[MVP (?P<mvp>[1-9][0-9]*)\] (?P<text>\S.*)$"
)
COMMIT = re.compile(rf"^(?P<type>{_TYPE})\((?P<scope>[a-z0-9]+(?:-[a-z0-9]+)*)\): (?P<text>\S.*)$")
BRANCH = re.compile(rf"^(?:{_TYPE})/[a-z0-9]+(?:-[a-z0-9]+)*$")
PROMOTION_BRANCHES = ("develop", "staging")
REQUIRED_HEADINGS = (
    "Purpose",
    "What",
    "Why",
    "How",
    "Changes Introduced",
    "Testing & Validation",
    "Impact",
    "Dependencies",
    "Status",
)
MAX_TITLE = 110
MAX_COMMIT_SUBJECT = 100

# Which pull requests may target which branch: develop <- feature branches, staging <- develop, main <- staging.
FLOW = {"develop": "feature branch", "staging": "develop", "main": "staging"}

TYPE_LABELS = {
    "feat": "enhancement",
    "fix": "bug",
    "docs": "documentation",
    "refactor": "refactor",
    "test": "testing",
    "perf": "performance",
    "ci": "ci-cd",
    "build": "infrastructure",
    "security": "security",
}

# First matching prefix adds its label; a path can add several labels.
PATH_LABELS: tuple[tuple[str, str], ...] = (
    ("frontend/", "frontend"),
    ("ebrain/web/", "frontend"),
    ("ebrain/api/", "backend"),
    ("ebrain/engine/", "backend"),
    ("ebrain/contracts/", "backend"),
    ("ebrain/db/", "database"),
    ("ebrain/cli/", "integration"),
    ("ebrain/mcp/", "integration"),
    ("ebrain/auth/", "integration"),
    (".github/workflows/", "ci-cd"),
    ("Dockerfile", "deployment"),
    ("render.yaml", "deployment"),
    ("deploy/", "deployment"),
    ("requirements", "infrastructure"),
    ("pyproject.toml", "infrastructure"),
    ("docs/", "documentation"),
    ("tests/", "testing"),
)


def check_title(title: str) -> list[str]:
    problems = []
    if not TITLE.match(title):
        problems.append(
            "The title must be `<type>(<scope>): [MVP <number>] <description>`, "
            f"with type one of {', '.join(TYPES)}. Example: `feat(memory): [MVP 1] Add memory search`."
        )
    if len(title) > MAX_TITLE:
        problems.append(f"The title has {len(title)} characters; the limit is {MAX_TITLE}.")
    return problems


def check_body(body: str) -> list[str]:
    found = {line[3:].strip() for line in body.splitlines() if line.startswith("## ")}
    missing = [heading for heading in REQUIRED_HEADINGS if heading not in found]
    if missing:
        return ["The description must use the pull request template. Missing sections: " + ", ".join(missing) + "."]
    return []


def check_branch(name: str) -> list[str]:
    if name in PROMOTION_BRANCHES or BRANCH.match(name):
        return []
    return [
        f"The branch `{name}` must be `<type>/<short-description>` in lower case, for example `feat/memory-search`."
    ]


def check_flow(base: str, head: str) -> list[str]:
    if base not in FLOW:
        return []  # other bases (for example a long-running branch) are not part of the promotion flow
    required = FLOW[base]
    if required == "feature branch":
        if head in ("main", "staging", "develop"):
            return [f"Pull requests into `develop` must come from a feature branch, not `{head}`."]
        return []
    if head != required:
        return [f"Pull requests into `{base}` must come from `{required}`, not `{head}`. See CONTRIBUTING.md."]
    return []


def check_commit_subjects(subjects: list[str]) -> list[str]:
    problems = []
    for subject in subjects:
        if subject.startswith(("Merge ", "Revert ")):
            continue
        if not COMMIT.match(subject):
            problems.append(f"Commit subject not in `<type>(<scope>): <description>` form: {subject!r}")
        elif len(subject) > MAX_COMMIT_SUBJECT:
            problems.append(f"Commit subject over {MAX_COMMIT_SUBJECT} characters: {subject!r}")
    return problems


def labels_for(title: str, paths: list[str]) -> list[str]:
    labels: list[str] = []
    match = TITLE.match(title)
    if match:
        type_label = TYPE_LABELS.get(match["type"])
        if type_label:
            labels.append(type_label)
        labels.append(f"mvp-{match['mvp']}")
    for path in paths:
        for prefix, label in PATH_LABELS:
            if path.startswith(prefix) and label not in labels:
                labels.append(label)
    return labels


def _git_subjects(revision_range: str) -> list[str]:
    out = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s", revision_range], capture_output=True, text=True, check=True
    )
    return [line for line in out.stdout.splitlines() if line]


def _report(problems: list[str]) -> int:
    for problem in problems:
        print(f"ERROR: {problem}")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    command, args = argv[1], argv[2:]
    if command == "title" and len(args) == 1:
        return _report(check_title(args[0]))
    if command == "body" and len(args) == 1:
        return _report(check_body(args[0]))
    if command == "branch" and len(args) == 1:
        return _report(check_branch(args[0]))
    if command == "flow" and len(args) == 2:
        return _report(check_flow(args[0], args[1]))
    if command == "commits" and len(args) == 1:
        return _report(check_commit_subjects(_git_subjects(args[0])))
    if command == "labels" and len(args) == 2:
        title = args[0]
        paths = [line.strip() for line in open(args[1], encoding="utf-8") if line.strip()]
        print(",".join(labels_for(title, paths)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
