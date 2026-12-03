"""A stand-in authentication server over real loopback HTTP, and the real API served beside it.

The stand-in rotates refresh tokens and ends a whole session when a spent one is presented again, which is
stricter than the hosted service. It is not evidence about the hosted service. All data is synthetic.
"""

import base64
import hashlib
import json
import secrets
import threading
import time
import uuid
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import jwt
import uvicorn
from cryptography.hazmat.primitives.asymmetric import ec
from fake_auth import github_identity
from starlette.applications import Starlette
from starlette.routing import Mount

from ebrain.api.app import create_api
from ebrain.auth.supabase import SupabaseAuth
from ebrain.cli.storage import Credential
from ebrain.runtime import build
from ebrain.settings import AuthSettings, load

PUBLISHABLE = "sb_publishable_synthetic"


class AuthWorld:
    def __init__(self):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.user_id = str(uuid.uuid4())
        self.identities = [github_identity()]
        self.lifetime = 3600
        self.down = False
        self.banned = False
        self.sessions = {}  # id -> {"refresh": str, "spent": set, "active": bool}
        self.codes = {}  # code -> challenge
        self.requests = []
        self.secrets = []  # every code, verifier and token ever handled, to check that none is printed
        self.lock = threading.Lock()
        self.url = ""

    # sessions

    def access_token(self, session_id, lifetime=None):
        now = int(time.time())
        claims = {
            "sub": self.user_id,
            "iss": f"{self.url}/auth/v1",
            "aud": "authenticated",
            "exp": now + (self.lifetime if lifetime is None else lifetime),
            "session_id": session_id,
            "jti": secrets.token_hex(8),
            "amr": [{"method": "oauth", "timestamp": now}],
        }
        token = jwt.encode(claims, self.key, algorithm="ES256")
        self.secrets.append(token)
        return token

    def _tokens(self, session_id):
        refresh = secrets.token_urlsafe(24)
        self.secrets.append(refresh)
        self.sessions[session_id]["refresh"] = refresh
        return {"access_token": self.access_token(session_id), "refresh_token": refresh, "expires_in": self.lifetime}

    def new_session(self):
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {"refresh": "", "spent": set(), "active": True}
        return session_id, self._tokens(session_id)

    def revoke_all(self):
        for session in self.sessions.values():
            session["active"] = False

    def active(self):
        return [key for key, value in self.sessions.items() if value["active"]]

    def count(self, fragment):
        return sum(fragment in path for _, path in self.requests)

    def _live(self, headers):
        try:
            token = headers.get("Authorization", "").split()[-1]
            claims = jwt.decode(token, self.key.public_key(), algorithms=["ES256"], audience="authenticated")
        except (jwt.PyJWTError, IndexError):
            return None
        session = self.sessions.get(claims["session_id"])
        return claims["session_id"] if session and session["active"] else None

    # HTTP

    def answer(self, method, target, headers, body):
        url = urlsplit(target)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.requests.append((method, target))
        if self.down:
            return 503, {}, {}
        if url.path == "/auth/v1/authorize":  # stands for the whole GitHub round trip
            assert query["provider"] == "github" and query["code_challenge_method"] == "s256"
            code = str(uuid.uuid4())
            self.secrets.append(code)
            self.codes[code] = query["code_challenge"]
            return 302, {"Location": f"{query['redirect_to']}?{urlencode({'code': code})}"}, {}
        if headers.get("apikey") != PUBLISHABLE:
            return 401, {}, {}
        if url.path == "/auth/v1/token" and query["grant_type"] == "pkce":
            self.secrets.append(body["code_verifier"])
            digest = hashlib.sha256(body["code_verifier"].encode()).digest()
            challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
            if self.codes.pop(body["auth_code"], None) != challenge:
                return 400, {}, {"error_code": "bad_code_verifier"}
            return 200, {}, self.new_session()[1]
        if url.path == "/auth/v1/token" and query["grant_type"] == "refresh_token":
            given = body["refresh_token"]
            for session_id, session in self.sessions.items():
                if given in session["spent"]:
                    session["active"] = False
                    return 400, {}, {"error_code": "refresh_token_already_used"}
                if given == session["refresh"]:
                    if not session["active"] or self.banned:
                        return 400, {}, {"error_code": "user_banned" if self.banned else "session_not_found"}
                    session["spent"].add(given)
                    return 200, {}, self._tokens(session_id)
            return 400, {}, {"error_code": "refresh_token_not_found"}
        session_id = self._live(headers)
        if session_id is None:
            return 403, {}, {"error_code": "session_not_found"}
        if url.path == "/auth/v1/user":
            user = {"id": self.user_id, "identities": self.identities}
            if self.banned:
                user["banned_until"] = "2099-01-01T00:00:00Z"
            return 200, {}, user
        if url.path == "/auth/v1/logout":
            assert query["scope"] == "local"
            self.sessions[session_id]["active"] = False
            return 204, {}, None
        return 404, {}, {}

    @contextmanager
    def serving(self):
        world = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_any(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length)
                with world.lock:
                    status, headers, payload = world.answer(
                        self.command, self.path, self.headers, json.loads(raw) if raw else None
                    )
                content = b"" if payload is None else json.dumps(payload).encode()
                self.send_response(status)
                for name, value in {**headers, "Content-Length": str(len(content))}.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(content)

            do_GET = do_POST = handle_any

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        self.url = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        try:
            yield self
        finally:
            server.shutdown()
            server.server_close()


@contextmanager
def api_server(world, env, publishable=PUBLISHABLE):
    """The real API on loopback HTTP, confirming every session with the stand-in."""
    settings = AuthSettings(world.url, publishable, f"{world.url}/auth/v1")
    auth = SupabaseAuth(settings, signing_key=lambda token: world.key.public_key())
    app = Starlette(routes=[Mount("/api", app=create_api(build(load(env), auth=auth)))])
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_config=None, access_log=False))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 20
    while not server.started:
        assert thread.is_alive() and time.monotonic() < deadline, "the API did not start"
        time.sleep(0.02)
    try:
        yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join(10)


def browser(seen=None):
    """Stands for the user's browser: follows the redirects and keeps the cookie. No real browser is opened."""

    def open_page(url):
        with httpx.Client(follow_redirects=True, trust_env=False) as page:
            response = page.get(url)
        if seen is not None:
            seen.append(response)
        return True

    return open_page


def stored_session(store, world, server, agent="claude-code", expires_in=3600):
    """A credential as `login` would store it, for tests that start signed in."""
    _, tokens = world.new_session()
    credential = Credential(
        agent=agent,
        server=server,
        supabase_url=world.url,
        publishable_key=PUBLISHABLE,
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        expires_at=int(time.time()) + expires_in,
        github_login="synthetic-dev",
    )
    with store.locked(agent):
        store.save(credential)
    return credential
