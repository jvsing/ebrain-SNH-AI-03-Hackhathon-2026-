"""The pull request, commit and branch rules that CONTRIBUTING.md describes."""

import pytest

from scripts import check_pr_standards as rules

GOOD_TITLES = [
    "feat(memory): [MVP 1] Implement deterministic memory engine",
    "fix(memory): [MVP 1] Resolve memory search scope selection",
    "docs(architecture): [MVP 2] Document the organization space",
    "security(secrets): [MVP 1] Keep local secrets outside the repository",
    "chore(release): [MVP 1] Promote develop to staging",
]
BAD_TITLES = [
    "S00 walking skeleton",
    "4/6: S01 data access and S03 API",
    "feat: [MVP 1] Missing scope",
    "feat(memory): Missing MVP number",
    "feat(Memory): [MVP 1] Scope must be lower case",
    "feature(memory): [MVP 1] Unknown type",
    "feat(memory): [MVP 0] MVP numbers start at 1",
    "feat(memory): [MVP 1] ",
    "feat(memory): [MVP 1] " + "x" * 120,
]


@pytest.mark.parametrize("title", GOOD_TITLES)
def test_good_titles_pass(title: str) -> None:
    assert rules.check_title(title) == []


@pytest.mark.parametrize("title", BAD_TITLES)
def test_bad_titles_are_refused(title: str) -> None:
    assert rules.check_title(title)


@pytest.mark.parametrize(
    "name", ["feat/memory-search", "fix/authentication", "docs/system-architecture", "develop", "staging"]
)
def test_good_branches_pass(name: str) -> None:
    assert rules.check_branch(name) == []


@pytest.mark.parametrize(
    "name", ["main", "task/s00-integration", "feat/Memory_Search", "feat/", "frontend/signin-hero-layout", "feat/a/b"]
)
def test_bad_branches_are_refused(name: str) -> None:
    assert rules.check_branch(name)


def test_promotion_flow() -> None:
    assert rules.check_flow("develop", "feat/memory-search") == []
    assert rules.check_flow("staging", "develop") == []
    assert rules.check_flow("main", "staging") == []
    assert rules.check_flow("main", "develop")
    assert rules.check_flow("main", "feat/memory-search")
    assert rules.check_flow("staging", "feat/memory-search")
    assert rules.check_flow("develop", "staging")
    assert rules.check_flow("some-long-running-branch", "feat/x") == []


def test_commit_subjects() -> None:
    ok = [
        "feat(memory): add search",
        "fix(auth): keep the return link",
        "Merge pull request #5 from x/y",
        'Revert "feat(a): b"',
    ]
    assert rules.check_commit_subjects(ok) == []
    bad = rules.check_commit_subjects(["Add search", "feat: no scope", "feat(memory): " + "x" * 100])
    assert len(bad) == 3


def test_labels_follow_type_paths_and_milestone() -> None:
    labels = rules.labels_for(
        "feat(frontend): [MVP 2] Add organization space",
        ["frontend/src/App.tsx", "ebrain/api/app.py", "tests/ui/test_x.py", "docs/a.md"],
    )
    assert labels == ["enhancement", "mvp-2", "frontend", "backend", "testing", "documentation"]
    assert rules.labels_for("not a valid title", ["Dockerfile"]) == ["deployment"]
    assert rules.labels_for("chore(release): [MVP 1] Promote", []) == ["mvp-1"]


def test_description_needs_every_template_section() -> None:
    full = "\n".join(f"## {heading}\ntext" for heading in rules.REQUIRED_HEADINGS)
    assert rules.check_body(full) == []
    assert rules.check_body(full.replace("## Impact", "## Effects"))
    assert rules.check_body("")
