import json
from pathlib import Path

from ebrain.contracts.vocabulary import ClaimStatus, RelationType, ResolutionAction
from ebrain.engine.rules import EXPLANATIONS

FRONTEND = Path(__file__).resolve().parents[1] / "frontend" / "src"


def test_decision_labels_cover_the_contract_vocabulary():
    labels = json.loads((FRONTEND / "content" / "decision-labels.json").read_text(encoding="utf-8"))
    assert set(labels["actions"]) == set(ResolutionAction)
    assert set(labels["statuses"]) == set(ClaimStatus)
    assert set(labels["relations"]) == set(RelationType)
    assert all(set(directions) == {"IN", "OUT"} for directions in labels["relations"].values())
    assert len({action["label"] for action in labels["actions"].values()}) == len(ResolutionAction)
    reasons = json.loads((FRONTEND / "content" / "decision-reasons.json").read_text(encoding="utf-8"))
    assert set(reasons) == set(EXPLANATIONS)


def test_signin_media_matches_the_approved_assets_and_budget():
    prepared = FRONTEND.parents[1] / "docs" / "frontend-migration" / "before_g4" / "assets"
    for name, budget in (("signin-hero.mp4", 3_145_728), ("signin-hero-poster.jpg", 150_000)):
        asset = FRONTEND / "assets" / "signin" / name
        assert 0 < asset.stat().st_size <= budget
        assert asset.read_bytes() == (prepared / name).read_bytes()
