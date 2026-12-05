"""Export synthetic examples of the Streamlit form's payload, validation and save key."""

import argparse
import json
import sys
from dataclasses import asdict, replace
from datetime import date, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "frontend" / "src" / "lib" / "submission-fixtures.json"
sys.path.insert(0, str(ROOT))

from ebrain.contracts.vocabulary import ChangeHint, SourceKind, TemporalKind  # noqa: E402
from ebrain.web import logic  # noqa: E402

NONCE = "0123456789abcdef"


def cases():
    after = date(2026, 2, 1)
    before = date(2026, 2, 3)
    source = "SYNTHETIC café ☕ and orchid 🌸."
    claim = logic.ClaimDraft(
        subject=" Café service ",
        aliases=" café, café gateway ",
        predicate="filter",
        value=" orchid 🌸 ",
        scope="environment=production\ncomponent=api",
        excerpt="orchid 🌸",
        temporal_kind=TemporalKind.OVERRIDE,
        valid_from=logic.clock(after, time(4, 15)),
        valid_to=logic.clock(before, None),
        change_hint=ChangeHint.REFINES,
        depends_on="Service | runtime | mode=live; environment=production\nGateway | version",
    )
    draft = logic.Draft(
        project=" synthetic-plant ",
        source_kind=SourceKind.LOG,
        source_label=" SYNTHETIC report ",
        title=" Demo ",
        author=" Synthetic author ",
        origin_ref=" docs/test.md ",
        content=source,
        unverified=True,
        echo=True,
        claims=[claim],
    )
    inputs = {
        "bounded override with aliases and dependencies": draft,
        "valid source only": replace(draft, claims=[]),
        "source missing": logic.Draft(),
        "quote mismatch": replace(draft, claims=[replace(claim, excerpt="different")]),
        "duplicate scope key": replace(draft, claims=[replace(claim, scope="project=A\nproject=B")]),
        "override missing end": replace(draft, claims=[replace(claim, valid_to=None)]),
    }
    for name, case in inputs.items():
        form = asdict(case)
        for item in form["claims"]:
            for key, prefix in (("valid_from", "from"), ("valid_to", "to")):
                stamp = item.pop(key)
                item[f"{prefix}Day"] = stamp.date().isoformat() if stamp else ""
                item[f"{prefix}Time"] = stamp.strftime("%H:%M") if stamp else ""
            item["change_hint"] = item["change_hint"] or ""
        submission, errors = logic.build_submission(case, NONCE, "probe-key-only", True)
        if submission:
            fingerprint = logic.fingerprint(submission)
            yield {
                "name": name,
                "draft": form,
                "payload": submission.model_dump(mode="json"),
                "save_key": logic.save_key(NONCE, fingerprint),
            }
        else:
            yield {"name": name, "draft": form, "errors": errors}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps({"nonce": NONCE, "cases": list(cases())}, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Submission fixtures changed. Run python scripts/export_submission_fixtures.py.")
    else:
        OUTPUT.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
