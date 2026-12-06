"""Keep the Mermaid copies in the README and the diagrams page equal to their `.mmd` sources.

python scripts/sync_diagrams.py           # rewrite the copies
python scripts/sync_diagrams.py --check   # exit 1 if a copy is out of date
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs" / "architecture" / "diagrams"
PAGES = (ROOT / "README.md", SOURCES / "README.md")
BLOCK = re.compile(r"(<!-- diagram: (?P<name>[a-z0-9-]+) -->\n```mermaid\n)(?P<body>.*?)(```)", re.S)


def source(name: str) -> str:
    """The diagram text without its `%%` comment lines, which describe the file and not the diagram."""
    lines = (SOURCES / f"{name}.mmd").read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if not line.startswith("%%")).strip() + "\n"


def sync(text: str) -> str:
    return BLOCK.sub(lambda m: m.group(1) + source(m["name"]) + m.group(4), text)


def main(argv: list[str]) -> int:
    stale = []
    for page in PAGES:
        old = page.read_text(encoding="utf-8")
        new = sync(old)
        if new != old:
            stale.append(page.name)
            if "--check" not in argv:
                page.write_text(new, encoding="utf-8", newline="\n")
    if "--check" in argv and stale:
        print("Out of date: " + ", ".join(stale) + ". Run: python scripts/sync_diagrams.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
