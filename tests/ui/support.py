"""Synthetic fixtures sent to the real local API through a browser's session."""

from uuid import uuid4


def write(page, origin, path, body):
    session = page.request.get(f"{origin}/api/v1/session")
    assert session.ok
    csrf = session.json()["csrf_token"]
    response = page.request.post(f"{origin}/api/v1/{path}", headers={"Origin": origin, "X-CSRF-Token": csrf}, data=body)
    assert response.ok, (path, response.status)
    return response.json()


def seed(
    page,
    origin,
    content,
    value=None,
    *,
    subject="SYNTHETIC printer",
    predicate="location",
    project="synthetic-ui",
    kind="LOG",
    agent="CODEX",
    title="SYNTHETIC source session",
    **fields,
):
    nonce = uuid4().hex
    candidates = (
        []
        if value is None
        else [
            {
                "subject": subject,
                "predicate": predicate,
                "value": value,
                "evidence_ref": "source",
                "excerpt": content,
                **fields,
            }
        ]
    )
    return write(
        page,
        origin,
        "submissions",
        {
            "session": {"agent_kind": agent, "external_session_id": nonce, "title": title, "project": project},
            "evidence": [
                {"ref": "source", "source_kind": kind, "source_label": "SYNTHETIC test evidence", "content": content}
            ],
            "candidates": candidates,
            "idempotency_key": f"synthetic-{nonce}",
        },
    )
