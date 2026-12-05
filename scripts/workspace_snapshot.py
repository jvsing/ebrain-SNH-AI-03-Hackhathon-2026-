"""Read-only record IDs of your own workspace, to compare before and after a release (gates G1 and G4).

    python scripts/workspace_snapshot.py before.json                    save the IDs
    python scripts/workspace_snapshot.py after.json --compare before.json

Uses the signed-in connection of one agent (`ebrain login`). Only IDs and counts are saved: no memory content.
Keep the files outside the repository. It compares the latest 200 sessions and up to 1000 graph records.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ebrain.cli.connection import Connection  # noqa: E402
from ebrain.cli.errors import CliError  # noqa: E402
from ebrain.cli.storage import AGENTS, CredentialStore  # noqa: E402
from ebrain.contracts import views as v  # noqa: E402
from ebrain.contracts.graph import GraphPayload  # noqa: E402


def snapshot(connection: Connection) -> dict[str, list[str]]:
    sessions, _ = connection.call("GET", "/v1/sessions", v.SessionList, params={"limit": 200})
    graph, _ = connection.call("GET", "/v1/graph", GraphPayload, params={"include_evidence": "true", "limit": 1000})
    found = {"sessions": sorted(str(item.session_id) for item in sessions.items)}
    for node in graph.nodes:
        found.setdefault(node.kind.value.lower() + "_nodes", []).append(node.id)
    found["edges"] = [edge.id for edge in graph.edges]
    return {name: sorted(ids) for name, ids in found.items()}


def differences(before: dict[str, list[str]], after: dict[str, list[str]]) -> list[str]:
    lines = []
    for name in sorted(before.keys() | after.keys()):
        old, new = set(before.get(name, [])), set(after.get(name, []))
        if old != new:
            lines.append(f"{name}: {len(old - new)} missing, {len(new - old)} added")
    return lines


def main() -> int:
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("output", type=Path)
    options.add_argument("--agent", choices=sorted(AGENTS), default="claude-code")
    options.add_argument("--compare", type=Path)
    chosen = options.parse_args()
    if ROOT in chosen.output.resolve().parents:
        print("Choose a file outside the repository.", file=sys.stderr)
        return 1
    try:
        found = snapshot(Connection(CredentialStore(), chosen.agent))
    except CliError as problem:
        print(f"Not read: {problem}", file=sys.stderr)
        return 1
    chosen.output.write_text(json.dumps(found, indent=2), encoding="utf-8")
    print(", ".join(f"{name}: {len(ids)}" for name, ids in found.items()))
    if chosen.compare is None:
        return 0
    changed = differences(json.loads(chosen.compare.read_text(encoding="utf-8")), found)
    print("\n".join(changed) if changed else "Identical by ID.")
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
