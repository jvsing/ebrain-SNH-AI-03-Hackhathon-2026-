"""Export synthetic Memory Mesh inputs and the Streamlit panel outputs for parity tests."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "frontend" / "src" / "features" / "mesh" / "fixtures.json"
sys.path.insert(0, str(ROOT))

from ebrain.contracts import views as v  # noqa: E402
from ebrain.contracts.graph import GraphPayload  # noqa: E402
from ebrain.contracts.vocabulary import SupportRole  # noqa: E402
from ebrain.web.mesh import component, panels  # noqa: E402

MEMORY = "00000000-0000-0000-0000-000000000102"
SNAPSHOT = "00000000-0000-0000-0000-000000000300"
STAMP = "2026-09-10T11:00:00Z"


def fixture():
    source = ROOT / "docs" / "contracts" / "examples" / "mesh-v2-graph.sample.json"
    graph = GraphPayload.model_validate_json(source.read_text(encoding="utf-8"))
    memory = v.MemorySummary.model_validate(
        {
            "memory_id": MEMORY,
            "project": "synthetic-shop",
            "subject": "Server A",
            "predicate": "runtime",
            "value": "3.12",
            "scope": {"environment": "synthetic-production", "component": "api"},
            "layer": "BASE",
            "status": "ACCEPTED",
            "confidence": "MEDIUM",
            "stale": False,
            "in_effect": True,
            "reason_code": "SYNTHETIC_CASE",
            "explanation": "SYNTHETIC version",
            "valid_from": STAMP,
            "valid_to": None,
        }
    )
    evidence = v.EvidenceView.model_validate(
        {
            "evidence_id": "00000000-0000-0000-0000-000000000202",
            "session_id": "00000000-0000-0000-0000-000000000400",
            "agent_kind": "CLAUDE_CODE",
            "source_kind": "LOG",
            "source_label": "SYNTHETIC build log",
            "trust_class": "TRUSTED",
            "author_label": None,
            "origin_ref": None,
            "observed_at": STAMP,
            "excerpt": "SYNTHETIC <b>runtime 3.12</b>",
            "role": "SUPPORTS",
            "independent": True,
            "is_ebrain_echo": False,
        }
    )
    opposing = evidence.model_copy(update={"role": SupportRole.OPPOSES, "excerpt": "SYNTHETIC conflicting log"})
    request = v.AskRequest(question="runtime", scope={"component": "api"})
    result = v.AskResult.model_validate(
        {
            "question": request.question,
            "answers": [memory],
            "needs_context": ["environment=synthetic-production"],
            "unknown": False,
            "snapshot_id": SNAPSHOT,
            "evidence_path": f"/?snapshot={SNAPSHOT}",
            "valid_at": STAMP,
            "known_at": STAMP,
        }
    )
    snapshot = v.Snapshot.model_validate(
        {
            "snapshot_id": SNAPSHOT,
            "question": request.question,
            "created_at": STAMP,
            "valid_at": STAMP,
            "known_at": STAMP,
            "rule_set_version": "mvp-1",
            "unavailable": False,
            "items": [
                {"role": "SUPPORTING", "memory": memory, "evidence": None, "description": None},
                {"role": "OPPOSING", "memory": None, "evidence": opposing, "description": None},
                {"role": "SUPPORTING", "memory": None, "evidence": evidence, "description": None},
            ],
        }
    )
    detail = v.MemoryDetail.model_validate(
        {
            "memory": memory,
            "evidence": [evidence],
            "versions": [
                {
                    "status": "HISTORICAL",
                    "confidence": "MEDIUM",
                    "valid_from": None,
                    "valid_to": STAMP,
                    "known_from": STAMP,
                    "known_to": None,
                    "reason_code": "SYNTHETIC_CASE",
                    "explanation": "SYNTHETIC earlier version",
                }
            ],
            "relations": [
                {
                    "type": "SUPERSEDES",
                    "direction": "OUT",
                    "memory_id": "00000000-0000-0000-0000-000000000101",
                    "label": "SYNTHETIC earlier value",
                    "status": "HISTORICAL",
                }
            ],
        }
    )
    found = panels.remember(request, result)
    assert found
    return {
        "graph": graph.model_dump(mode="json"),
        "request": request.model_dump(mode="json"),
        "result": result.model_dump(mode="json"),
        "snapshot": snapshot.model_dump(mode="json"),
        "detail": detail.model_dump(mode="json"),
        "expected": {
            "graph": component.view_model(graph),
            "find": panels.find_data(7, found, snapshot, graph),
            "gone": panels.find_data(7, found, snapshot.model_copy(update={"unavailable": True}), graph),
            "detail": panels.detail_data(8, detail),
            "missing": panels.detail_message(8, memory.memory_id),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps(fixture(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Mesh fixtures changed. Run python scripts/export_panel_fixtures.py.")
    else:
        OUTPUT.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
