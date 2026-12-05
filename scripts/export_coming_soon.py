"""Export the Streamlit Coming soon copy used by the React page."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "frontend" / "src" / "content" / "coming-soon.json"
sys.path.insert(0, str(ROOT))

from ebrain.web.ui.coming_soon import FEATURES, TEAMS  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    features = [asdict(feature) for feature in FEATURES if feature.group != TEAMS]
    rendered = json.dumps(features, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Coming soon copy changed. Run python scripts/export_coming_soon.py.")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
