"""Fallback for docs/demo-guide.md: sends one demonstration step exactly as written, if a live agent misbehaves.

    python scripts/submit_demo.py A1            preview: shows the decisions, stores nothing
    python scripts/submit_demo.py A1 --save     store it in your workspace
    python scripts/submit_demo.py A1 --save --suffix r2    the same in a second, separate project label

It uses the signed-in connection of the step's agent (`ebrain login`), so the record is filed under that agent.
Say so when presenting: this is the script, not the agent. All content is synthetic.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ebrain.cli.connection import Connection  # noqa: E402
from ebrain.cli.errors import CliError  # noqa: E402
from ebrain.cli.storage import AGENTS, CredentialStore  # noqa: E402
from ebrain.contracts import views as v  # noqa: E402
from ebrain.contracts.submission import Submission  # noqa: E402
from ebrain.mcp.server import derived_key  # noqa: E402

DEMOS = ROOT / "docs" / "demos"


def steps() -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    found: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for path in sorted(DEMOS.glob("*.json")):
        demo = json.loads(path.read_text(encoding="utf-8"))
        found.update({step["id"]: (demo, step) for step in demo["steps"]})
    return found


def project_of(demo: dict[str, Any], suffix: str = "") -> str:
    return f"{demo['project']}-{suffix}" if suffix else str(demo["project"])


def submission(demo: dict[str, Any], step: dict[str, Any], save: bool, suffix: str = "") -> Submission:
    session = step["session"] | {"project": project_of(demo, suffix), "agent_kind": AGENTS[step["agent"]]}
    if suffix:
        session["external_session_id"] += f"-{suffix}"
    made = Submission.model_validate(
        {
            "session": session,
            "evidence": step["evidence"],
            "candidates": step["candidates"],
            "idempotency_key": "not-yet-derived",
            "dry_run": not save,
        }
    )
    return made.model_copy(update={"idempotency_key": derived_key(made)})


def main() -> int:
    known = steps()
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("step", choices=sorted(known))
    options.add_argument("--save", action="store_true", help="store it; without this it is only a preview")
    options.add_argument("--suffix", default="", help="use <project>-<suffix>, to rehearse apart from the real run")
    chosen = options.parse_args()
    demo, step = known[chosen.step]
    try:
        connection = Connection(CredentialStore(), step["agent"])
        result, _ = connection.call(
            "POST", "/v1/submissions", v.SubmissionResult, body=submission(demo, step, chosen.save, chosen.suffix)
        )
    except CliError as problem:
        print(f"Not sent: {problem}", file=sys.stderr)
        return 1
    state = "stored" if chosen.save else "PREVIEW, nothing stored"
    print(f"{chosen.step} as {step['agent']} in project {project_of(demo, chosen.suffix)}: {state}")
    for decision in result.decisions:
        print(f"  {decision.action.value}  {decision.reason_code}  {decision.explanation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
