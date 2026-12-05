"""Keep the published compatibility table equal to the React page."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "frontend" / "src" / "content" / "compatibility.json"
OUTPUT = ROOT / "docs" / "compatibility.md"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    header = ["Capability", *data["platforms"]]
    rows = [header, ["---"] * len(header), *data["capabilities"]]
    lines = ["# Compatibility", "", data["summary"], "", *(f"| {' | '.join(row)} |" for row in rows)]
    rendered = "\n".join(lines) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Compatibility changed. Run python scripts/export_compatibility.py.")
    else:
        OUTPUT.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
