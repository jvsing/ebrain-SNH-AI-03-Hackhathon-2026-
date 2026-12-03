"""Renders the MVP contract to docs/contracts/openapi-mvp.yaml. `--check` fails if the file is out of date."""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ebrain.contracts.api import contract_app  # noqa: E402

TARGET = ROOT / "docs" / "contracts" / "openapi-mvp.yaml"
HEADER = "# Generated from ebrain/contracts by scripts/export_contract.py. Do not edit by hand.\n"


def render() -> str:
    document = contract_app().openapi()
    return HEADER + yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=110)


def main() -> int:
    text = render()
    if "--check" in sys.argv:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current.replace("\r\n", "\n") != text:
            print("openapi-mvp.yaml is out of date; run scripts/export_contract.py")
            return 1
        print("contract is up to date")
        return 0
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
