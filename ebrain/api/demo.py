"""The labelled synthetic demonstration dataset (FR-051, single-user form). Nothing in it is real.

It holds submissions only. What E-BRAIN makes of them is decided by the engine, like any other submission.
Changing any entry needs a new DATASET label, so that old receipts are not mistaken for new content.
"""

from typing import Any

from ebrain.contracts.submission import Submission

DATASET = "demo-1"
PROJECT = "demo-payments (synthetic)"
PRODUCTION = {"environment": "production"}


def _entry(number: int, title: str, kind: str, label: str, content: str, *claims: dict[str, Any]) -> Submission:
    return Submission.model_validate(
        {
            "session": {
                "agent_kind": "DEMO",
                "external_session_id": f"ebrain-{DATASET}-{number}",
                "title": f"SYNTHETIC: {title}",
                "project": PROJECT,
            },
            "evidence": [{"ref": "e", "source_kind": kind, "source_label": f"SYNTHETIC {label}", "content": content}],
            "candidates": [{"evidence_ref": "e", **claim} for claim in claims],
            "idempotency_key": f"ebrain-{DATASET}-key-{number}",
        }
    )


def _claim(subject: str, predicate: str, value: str, excerpt: str, **extra: Any) -> dict[str, Any]:
    return {"subject": subject, "predicate": predicate, "value": value, "excerpt": excerpt, **extra}


def submissions() -> tuple[Submission, ...]:
    return (
        _entry(
            1,
            "initial runtime inventory",
            "DOCUMENT",
            "runtime inventory",
            "SYNTHETIC inventory: server-a production runs Python 3.10. "
            "The payments service wheels are built for cp310.",
            _claim(
                "Server A",
                "python version",
                "3.10",
                "server-a production runs Python 3.10",
                subject_aliases=["server-a"],
                scope=PRODUCTION,
                valid_from="2026-01-10T00:00:00Z",
            ),
            _claim(
                "Payments service",
                "wheel build",
                "cp310",
                "The payments service wheels are built for cp310",
                depends_on=[{"subject": "Server A", "predicate": "python version", "scope": PRODUCTION}],
            ),
        ),
        _entry(
            2,
            "queue region, first account",
            "USER_STATEMENT",
            "team note A",
            "SYNTHETIC team note: the payments queue region is ap-south-1.",
            _claim("Payments queue", "region", "ap-south-1", "the payments queue region is ap-south-1"),
        ),
        _entry(
            3,
            "queue region, second account",
            "USER_STATEMENT",
            "team note B",
            "SYNTHETIC team note: our payments queue lives in region eu-west-1.",
            _claim("Payments queue", "region", "eu-west-1", "our payments queue lives in region eu-west-1"),
        ),
        _entry(
            4,
            "runtime upgrade",
            "LOG",
            "deployment log",
            "SYNTHETIC deployment log 2026-11-03: server-a production migrated to Python 3.12.",
            _claim(
                "Server A",
                "python version",
                "3.12",
                "server-a production migrated to Python 3.12",
                scope=PRODUCTION,
                valid_from="2026-11-03T00:00:00Z",
                change_hint="SUPERSEDES",
            ),
        ),
        _entry(
            5,
            "an unverified agent guess",
            "AGENT_OBSERVATION",
            "agent note",
            "SYNTHETIC agent note: server-a production might still run Python 3.9.",
            _claim(
                "Server A",
                "python version",
                "3.9",
                "server-a production might still run Python 3.9",
                scope=PRODUCTION,
                modality="HEDGED",
            ),
        ),
        _entry(
            6,
            "database proposal",
            "USER_STATEMENT",
            "planning note",
            "SYNTHETIC planning note: we propose moving the payments database to PostgreSQL 17.",
            _claim(
                "Payments database",
                "engine",
                "PostgreSQL 17",
                "we propose moving the payments database to PostgreSQL 17",
                modality="PROPOSAL",
            ),
        ),
    )
