"""Browser-bound, single-use PKCE sign-in for the web app (D-53), proven in SPIKE-2.

start    -> new state and verifier (kept on the server) plus a binding secret in a cookie of THIS browser
callback -> needs that cookie, consumes the flow once, exchanges the code
handoff  -> the session reaches the Streamlit script through a second one-time cookie, never through a URL

State is in memory: the service runs as exactly one process (D-64). A restart only forces a new sign-in.
"""

import hashlib
import hmac
import re
import secrets
import threading
import time
from dataclasses import dataclass

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Route

from .supabase import AuthUnavailable, NotEligible, SupabaseAuth, Unauthenticated, pkce_pair

FLOW_COOKIE = "__Host-ebflow-"  # __Host-: Secure, Path=/, no Domain, so a sibling subdomain cannot plant it
HANDOFF_COOKIE = "__Host-ebhandoff"
FLOW_TTL = 300
HANDOFF_TTL = 60
MAX_PENDING = 500
START_PATH = "/ebrain-auth/start"
CALLBACK_PATH = "/ebrain-auth/callback"


@dataclass(frozen=True)
class _Flow:
    verifier: str
    binding: str
    at: float


@dataclass(frozen=True)
class _Handoff:
    token: str
    at: float


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class BrowserSignIn:
    def __init__(self, auth: SupabaseAuth | None, app_url: str, flow_ttl: int = FLOW_TTL) -> None:
        self.auth = auth
        self.app_url = app_url
        self.flow_ttl = flow_ttl
        self._lock = threading.Lock()
        self._flows: dict[str, _Flow] = {}
        self._handoffs: dict[str, _Handoff] = {}

    def routes(self) -> list[Route]:
        return [Route(START_PATH, self.start), Route(CALLBACK_PATH, self.callback)]

    def _prune(self) -> None:
        now = time.time()
        for key in [k for k, f in self._flows.items() if now - f.at > self.flow_ttl]:
            del self._flows[key]
        for key in [k for k, h in self._handoffs.items() if now - h.at > HANDOFF_TTL]:
            del self._handoffs[key]
        while len(self._flows) >= MAX_PENDING:
            del self._flows[next(iter(self._flows))]

    @staticmethod
    def _set(response: Response, name: str, value: str, max_age: int) -> None:
        response.set_cookie(name, value, max_age=max_age, path="/", secure=True, httponly=True, samesite="lax")

    def _finish(self, query: str = "") -> RedirectResponse:
        response = RedirectResponse(f"{self.app_url}/{query}", status_code=303)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    async def start(self, request: Request) -> Response:
        if self.auth is None:
            return self._finish("?signin=unavailable")
        state, binding = secrets.token_urlsafe(16), secrets.token_urlsafe(32)
        verifier, challenge = pkce_pair()
        with self._lock:
            self._prune()
            self._flows[state] = _Flow(verifier, _digest(binding), time.time())
        url = self.auth.authorize_url(f"{self.app_url}{CALLBACK_PATH}?flow={state}", challenge)
        response = RedirectResponse(url, status_code=303)
        response.headers["Cache-Control"] = "no-store"
        self._set(response, FLOW_COOKIE + state, binding, self.flow_ttl)
        return response

    async def callback(self, request: Request) -> Response:
        state = request.query_params.get("flow", "")
        code = request.query_params.get("code", "")
        if self.auth is None or not re.fullmatch(r"[A-Za-z0-9_-]{10,64}", state):
            return self._finish("?signin=failed")
        presented = request.cookies.get(FLOW_COOKIE + state, "")
        with self._lock:
            self._prune()
            flow = self._flows.get(state)
            # A browser without the binding secret neither uses nor destroys the flow.
            bound = flow is not None and hmac.compare_digest(flow.binding, _digest(presented))
            if bound:
                del self._flows[state]  # single use, whatever happens next
        if not bound or flow is None:
            return self._finish("?signin=failed")
        response = self._finish("?signin=failed")
        if code:
            try:
                token = await run_in_threadpool(self.auth.exchange_code, code, flow.verifier)
                await run_in_threadpool(self.auth.principal, token)
            except NotEligible:
                response = self._finish("?signin=not-eligible")
            except AuthUnavailable:
                response = self._finish("?signin=unavailable")
            except Unauthenticated:
                pass
            else:
                handoff = secrets.token_urlsafe(32)
                with self._lock:
                    self._handoffs[_digest(handoff)] = _Handoff(token, time.time())
                response = self._finish()
                self._set(response, HANDOFF_COOKIE, handoff, HANDOFF_TTL)
        response.delete_cookie(FLOW_COOKIE + state, path="/", secure=True, httponly=True, samesite="lax")
        return response

    def take_handoff(self, secret: str | None) -> str | None:
        if not secret:
            return None
        with self._lock:
            self._prune()
            entry = self._handoffs.pop(_digest(secret), None)
        return entry.token if entry else None
