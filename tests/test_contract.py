"""C0: the checked-in contract matches the code, the examples validate, and the graph payload cannot invent."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from openapi_spec_validator import validate

from ebrain.contracts import vocabulary
from ebrain.contracts.api import contract_app
from ebrain.contracts.graph import GraphPayload
from ebrain.contracts.submission import Submission

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "docs" / "contracts" / "examples"


def example(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def test_checked_in_contract_is_current_and_valid():
    run = subprocess.run([sys.executable, "scripts/export_contract.py", "--check"], cwd=ROOT, capture_output=True)
    assert run.returncode == 0, run.stdout.decode()
    validate(yaml.safe_load((ROOT / "docs/contracts/openapi-mvp.yaml").read_text(encoding="utf-8")))


def test_every_operation_but_health_readiness_notice_and_client_config_requires_a_session():
    document = contract_app().openapi()
    open_operations = {
        op["operationId"] for item in document["paths"].values() for op in item.values() if not op.get("security")
    }
    assert open_operations == {"getHealth", "getReadiness", "getNotice", "getClientConfig"}


def test_no_operation_accepts_a_client_chosen_workspace_or_owner():
    text = json.dumps(contract_app().openapi()["paths"])
    assert "workspace_id" not in text and "owner_user_id" not in text


def test_submission_example_validates_and_the_excerpt_is_really_quoted():
    submission = Submission.model_validate(example("mvp-submission.json"))
    content = {e.ref: e.content for e in submission.evidence}
    assert all(c.excerpt in content[c.evidence_ref] for c in submission.candidates)


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s["candidates"][0].update(evidence_ref="missing"),
        lambda s: s["candidates"][0].update(temporal_kind="OVERRIDE"),
        lambda s: s["candidates"][0].update(valid_from="2026-11-03T00:00:00"),
        lambda s: s.update(unexpected=True),
        lambda s: s.update(evidence=[]),
    ],
)
def test_invalid_submissions_are_refused(change):
    data = example("mvp-submission.json")
    change(data)
    with pytest.raises(ValueError):
        Submission.model_validate(data)


def test_graph_example_validates():
    assert GraphPayload.model_validate(example("mvp-graph.sample.json")).synthetic


@pytest.mark.parametrize(
    "change",
    [
        lambda g: g["edges"][2].update(evidence_ids=[]),  # a relation with nothing behind it
        lambda g: g["edges"][2].update(target="memory:not-in-payload"),
        lambda g: g["edges"][0].update(grouping=False),  # grouping passed off as a relation
        lambda g: g["nodes"][0].update(cluster_id="project:nowhere"),
    ],
)
def test_graph_payload_refuses_invented_structure(change):
    data = example("mvp-graph.sample.json")
    change(data)
    with pytest.raises(ValueError):
        GraphPayload.model_validate(data)


def test_schema_check_constraints_match_the_vocabulary():
    migration = (ROOT / "ebrain/db/migrations/versions/0002_mvp_memory.py").read_text(encoding="utf-8")
    for enum in (
        vocabulary.AgentKind,
        vocabulary.SourceKind,
        vocabulary.TrustClass,
        vocabulary.ClaimStatus,
        vocabulary.Confidence,
        vocabulary.RelationType,
        vocabulary.Modality,
        vocabulary.ForgetTargetKind,
    ):
        for member in enum:
            assert f"'{member.value}'" in migration, f"{enum.__name__}.{member.value} missing from the schema"
