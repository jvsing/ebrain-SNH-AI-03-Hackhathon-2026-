"""The real API on a real disposable PostgreSQL, with the stand-in auth server. All data is synthetic."""

import secrets
import sys
import uuid
from itertools import count
from pathlib import Path
from urllib.parse import urlparse

import httpx
import jwt
import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fake_auth import FakeAuth, github_identity  # noqa: E402
from starlette.applications import Starlette  # noqa: E402
from starlette.routing import Mount  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402
from test_database import ADMIN, APP_PASSWORD, database_url  # noqa: E402

from ebrain.api.app import create_api  # noqa: E402
from ebrain.api.notice import NOTICE_VERSION  # noqa: E402
from ebrain.runtime import build  # noqa: E402
from ebrain.settings import load  # noqa: E402

KEY = secrets.token_urlsafe(32)  # generated per run


class ManyUsers(FakeAuth):
    """One auth server, any number of accounts: /user answers for the subject of the presented token."""

    def __init__(self):
        self.account_response = {}
        super().__init__()

    def handle(self, request):
        if not request.url.path.endswith("/user"):
            return super().handle(request)
        token = request.headers["authorization"].split()[-1]
        subject = jwt.decode(token, options={"verify_signature": False})["sub"]
        if subject in self.account_response:
            return self.account_response[subject]
        identity = github_identity(user_name=f"synthetic-{subject[:8]}")
        return httpx.Response(200, json={"id": subject, "identities": [identity]})


def environment(name, **changes):
    server = urlparse(ADMIN)
    env = {
        "EBRAIN_ENV": "local",
        "DATABASE_URL": f"postgresql://ebrain_app@{server.hostname}:{server.port or 5432}/{name}",
        "DATABASE_PASSWORD": APP_PASSWORD,
        "EBRAIN_FINGERPRINT_KEY": KEY,
    }
    return {k: v for k, v in (env | changes).items() if v is not None}


class Service:
    def __init__(self, name, **changes):
        self.name = name
        self.auth = ManyUsers()
        runtime = build(load(environment(name, **changes)), auth=self.auth.client)
        self.app = Starlette(routes=[Mount("/api", app=create_api(runtime))])
        self.http = TestClient(self.app)

    def token(self, user_id):
        return self.auth.token(sub=str(user_id))

    def user(self, acknowledged=True):
        user = User(self, uuid.uuid4())
        if acknowledged:
            user.ok("POST", "/v1/me/notice", json={"version": NOTICE_VERSION})
        return user

    def rows(self, query, *params):
        """Reads as the database superuser, to check what is really stored."""
        with psycopg.connect(database_url(self.name)) as db:
            return db.execute(query, params).fetchall()


class User:
    def __init__(self, service, user_id):
        self.service = service
        self.id = user_id
        self.token = service.token(user_id)
        self._numbers = count(1)

    def call(self, method, path, **kwargs):
        headers = {"Authorization": f"Bearer {self.token}"}
        return self.service.http.request(method, "/api" + path, headers=headers, **kwargs)

    def ok(self, method, path, **kwargs):
        response = self.call(method, path, **kwargs)
        assert response.status_code == 200, (path, response.status_code, response.text)
        return response.json()

    def get(self, path, **params):
        return self.ok("GET", path, params=params)

    @property
    def workspace_id(self):
        return self.get("/v1/me")["workspace_id"]

    def body(self, content, *claims, kind="DOCUMENT", session=None, project="synthetic", **extra):
        number = next(self._numbers)
        return {
            "session": {
                "agent_kind": "CLAUDE_CODE",
                "external_session_id": session or f"synthetic-session-{number}",
                "title": f"SYNTHETIC session {number}",
                "project": project,
            },
            "evidence": [{"ref": "e", "source_kind": kind, "source_label": "SYNTHETIC source", "content": content}],
            "candidates": [{"evidence_ref": "e", "excerpt": content, **claim} for claim in claims],
            "idempotency_key": f"synthetic-key-{number}-{self.id}",
            **extra,
        }

    def say(self, content, *claims, **extra):
        return self.ok("POST", "/v1/submissions", json=self.body(content, *claims, **extra))

    def forget(self, kind, target):
        request = {"target_kind": kind, "target_id": target}
        preview = self.ok("POST", "/v1/forget/preview", json=request)
        confirm = request | {"expected_revision": preview["revision"], "confirm": True}
        return preview, self.ok("POST", "/v1/forget/confirm", json=confirm)


def claim(subject, predicate, value, **extra):
    return {"subject": subject, "predicate": predicate, "value": value, **extra}


def runtime_upgrade(user):
    """Python 3.10 with a dependent build, then a deployment log that supersedes it."""
    production = {"environment": "production"}
    first = user.say(
        "SYNTHETIC inventory: server-a production runs Python 3.10 and the wheels target cp310.",
        claim("Server A", "python version", "3.10", scope=production, valid_from="2026-01-10T00:00:00Z"),
        claim(
            "Payments service",
            "wheel build",
            "cp310",
            depends_on=[{"subject": "Server A", "predicate": "python version", "scope": production}],
        ),
    )
    second = user.say(
        "SYNTHETIC deployment log: server-a production migrated to Python 3.12.",
        claim(
            "Server A",
            "python version",
            "3.12",
            scope=production,
            valid_from="2026-11-03T00:00:00Z",
            change_hint="SUPERSEDES",
        ),
        kind="LOG",
    )
    return first, second
