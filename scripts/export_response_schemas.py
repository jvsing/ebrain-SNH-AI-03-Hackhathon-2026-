"""Export the response shapes the browser validates from the reviewed OpenAPI contract."""

import argparse
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "contracts" / "openapi-mvp.yaml"
DEST = ROOT / "frontend" / "src" / "lib" / "api" / "responses.json"


def shape(schema):
    if isinstance(schema, bool):
        return schema
    kept = {k: v for k, v in schema.items() if k in {"$ref", "type", "format", "required", "enum", "const"}}
    if "properties" in schema:
        kept["properties"] = {name: shape(value) for name, value in schema["properties"].items()}
    for key in ("items", "additionalProperties"):
        if key in schema:
            kept[key] = shape(schema[key])
    if "anyOf" in schema:
        kept["anyOf"] = [shape(value) for value in schema["anyOf"]]
    return kept


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    document = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
    responses = {
        f"{method.upper()} {path}": shape(info["responses"]["200"]["content"]["application/json"]["schema"])
        for path, methods in document["paths"].items()
        for method, info in methods.items()
        if "200" in info["responses"]
    }
    schemas = {name: shape(schema) for name, schema in document["components"]["schemas"].items()}
    rendered = json.dumps({"responses": responses, "schemas": schemas}, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not DEST.is_file() or DEST.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Browser response shapes changed. Run python scripts/export_response_schemas.py.")
    else:
        DEST.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
