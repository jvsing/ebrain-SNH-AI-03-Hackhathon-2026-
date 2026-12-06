"""Documentation that must not drift: diagrams, local links and the pull request template."""

import re
import subprocess
import sys
from pathlib import Path

from scripts import check_pr_standards as rules

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\((?!https?://|mailto:|#)([^)#\s]+)")


def test_diagram_copies_equal_their_sources() -> None:
    done = subprocess.run(
        [sys.executable, "scripts/sync_diagrams.py", "--check"], cwd=ROOT, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout


def test_every_diagram_source_is_embedded_in_its_page() -> None:
    page = (ROOT / "docs/architecture/diagrams/README.md").read_text(encoding="utf-8")
    for source in (ROOT / "docs/architecture/diagrams").glob("*.mmd"):
        assert f"<!-- diagram: {source.stem} -->" in page


def test_local_links_in_the_main_documents_resolve() -> None:
    broken = []
    for name in ("README.md", "CONTRIBUTING.md", "docs/development-history.md", "docs/architecture/diagrams/README.md"):
        path = ROOT / name
        for target in LINK.findall(path.read_text(encoding="utf-8")):
            if not (path.parent / target).exists():
                broken.append(f"{name}: {target}")
    assert broken == []


def test_the_pull_request_template_passes_its_own_check() -> None:
    template = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
    assert rules.check_body(template) == []
