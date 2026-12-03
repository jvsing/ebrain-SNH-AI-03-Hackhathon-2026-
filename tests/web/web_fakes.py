"""A scripted stand-in for the HTTP API and helpers for AppTest. All data is synthetic. It proves nothing
about the real API."""

import json
from uuid import UUID

import httpx

from ebrain.contracts import views as v

MEMORY_ID = UUID("00000000-0000-0000-0000-000000000101")
SESSION_ID = UUID("00000000-0000-0000-0000-000000000301")
EVIDENCE_ID = UUID("00000000-0000-0000-0000-000000000201")
SNAPSHOT_ID = UUID("00000000-0000-0000-0000-000000000401")
STAMP = "2026-11-03T00:00:00Z"
HOSTILE = "SYNTHETIC <script>alert(1)</script> **bold** [click](javascript:alert(1))"


def me(acknowledged=True):
    return {
        "user_id": "00000000-0000-0000-0000-000000000001",
        "github_login": "synthetic-dev",
        "notice_acknowledged": acknowledged,
        "workspace_id": "00000000-0000-0000-0000-000000000002" if acknowledged else None,
    }


def memory(status="ACCEPTED", value="SYNTHETIC 3.12", stale=False, memory_id=MEMORY_ID):
    return {
        "memory_id": str(memory_id),
        "project": "synthetic-project",
        "subject": "SYNTHETIC server",
        "predicate": "python version",
        "value": value,
        "scope": {"environment": "synthetic"},
        "layer": "BASE",
        "status": status,
        "confidence": "MEDIUM",
        "stale": stale,
        "reason_code": "SYNTHETIC_REASON",
        "explanation": "SYNTHETIC explanation",
        "valid_from": STAMP,
        "valid_to": None,
    }


def evidence():
    return {
        "evidence_id": str(EVIDENCE_ID),
        "session_id": str(SESSION_ID),
        "agent_kind": "WEB",
        "source_kind": "LOG",
        "source_label": "SYNTHETIC log",
        "trust_class": "TRUSTED",
        "author_label": None,
        "origin_ref": None,
        "observed_at": STAMP,
        "excerpt": "SYNTHETIC excerpt",
        "role": "SUPPORTS",
        "independent": True,
        "is_ebrain_echo": False,
    }


def session_summary():
    return {
        "session_id": str(SESSION_ID),
        "agent_kind": "WEB",
        "title": "SYNTHETIC session",
        "project": "synthetic-project",
        "author_label": None,
        "submitted_at": STAMP,
        "evidence_count": 1,
    }


def session_detail():
    return {
        "session": session_summary(),
        "evidence": [
            {
                "evidence_id": str(EVIDENCE_ID),
                "source_kind": "LOG",
                "source_label": "SYNTHETIC log",
                "trust_class": "TRUSTED",
                "content": HOSTILE,
                "observed_at": STAMP,
                "injection_flagged": True,
                "redaction_count": 0,
            }
        ],
    }


def preview(revision=7):
    return {
        "target_kind": "SESSION",
        "target_id": str(SESSION_ID),
        "revision": revision,
        "sessions": 1,
        "evidence_items": 1,
        "memories": 1,
        "dependents": 0,
        "warnings": ["SYNTHETIC warning"],
    }


def receipt():
    return {
        "operation_id": "00000000-0000-0000-0000-000000000501",
        "completed_at": STAMP,
        "revision": 8,
        "purged_evidence_items": 1,
        "purged_memories": 1,
    }


def submission_result(dry_run):
    return {
        "session_id": None if dry_run else str(SESSION_ID),
        "dry_run": dry_run,
        "revision": 3,
        "decisions": [
            {
                "candidate_index": 0,
                "action": "ACCEPT",
                "reason_code": "SYNTHETIC",
                "explanation": "SYNTHETIC decision",
                "memory_id": None if dry_run else str(MEMORY_ID),
                "affected_memory_ids": [],
            }
        ],
        "notices": [],
    }


def problem(status, code):
    body = v.Problem(type="/problems/synthetic", title="Synthetic", status=status, code=code, request_id="req_synth")
    return httpx.Response(status, json=body.model_dump(), headers={"content-type": "application/problem+json"})


def conflicts(*sides, subject="SYNTHETIC server", scope=None):
    found = {"subject": subject, "predicate": "version", "scope": scope or {}, "kind": "DISPUTED", "sides": sides}
    return {"items": [{**found, "sides": list(sides)}]}


def memory_list(*items):
    stamps = {"valid_at": "2026-11-18T00:00:00+05:30", "known_at": "2026-11-21T00:00:00+05:30"}
    return {"items": list(items), **stamps, "revision": 2}


class FakeApi:
    """Unscripted routes answer like the real framework does for a missing operation: a bare 404."""

    def __init__(self, **routes):
        self.routes = {}
        self.requests = []

    def on(self, method, path, answer, status=200):
        self.routes[(method, "/api" + path)] = (status, answer)
        return self

    def handle(self, request):
        self.requests.append(request)
        found = self.routes.get((request.method, request.url.path))
        if found is None:
            return httpx.Response(404, json={"detail": "Not Found"})
        status, answer = found
        if isinstance(answer, type) and issubclass(answer, Exception):
            raise answer("synthetic", request=request)
        if callable(answer):
            answer = answer(request)
        if isinstance(answer, httpx.Response):
            return answer
        return httpx.Response(status, json=answer)

    def http(self):
        return httpx.Client(transport=httpx.MockTransport(self.handle))

    def calls(self, method=None, path=None):
        return [
            r
            for r in self.requests
            if (method is None or r.method == method) and (path is None or r.url.path == "/api" + path)
        ]

    def bodies(self, method, path):
        return [json.loads(r.content) for r in self.calls(method, path)]


def page_script(page):
    """Runs one signed-in page through the real navigation (the session check has its own tests)."""
    import streamlit as st
    from web_fakes import me

    from ebrain.contracts import views
    from ebrain.web.client import ApiClient
    from ebrain.web.ui import shell

    if "flash" in st.session_state:  # a page ended the session; the entry script would now show sign-in
        st.stop()
    shell.run(ApiClient("http://synthetic.invalid/api", "synthetic-token"), views.Me(**me()), landing=page)


def rich_texts(at):
    """Everything Streamlit would interpret as markdown."""
    found = []
    for group in (at.markdown, at.caption, at.title, at.header, at.subheader):
        found += [str(item.value) for item in group]
    for group in (at.button, at.checkbox, at.expander):
        found += [str(item.label) for item in group]
    return found


def literal_texts(at):
    return [str(item.value) for group in (at.text, at.code) for item in group]


def all_text(at):
    return "\n".join(rich_texts(at) + literal_texts(at))
