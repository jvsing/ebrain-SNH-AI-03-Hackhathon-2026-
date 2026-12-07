"""Browser-bound PKCE and opaque, process-local React sessions."""

import hashlib
import hmac
import logging
import re
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Route

from .browser import FLOW_TTL, MAX_PENDING, record_link
from .supabase import (
    AccountDisabled,
    AuthUnavailable,
    NotEligible,
    Principal,
    SessionTokens,
    SupabaseAuth,
    Unauthenticated,
    pkce_pair,
)

COOKIE = "__Host-ebsid"
FLOW_COOKIE = "__Host-ebwflow-"
START_PATH = "/auth/web/start"
CALLBACK_PATH = "/auth/web/callback"
ABSOLUTE_TTL = 7 * 24 * 60 * 60
IDLE_TTL = 24 * 60 * 60
REFRESH_WINDOW = 60
MAX_SESSIONS = 4096
CONSENT_REQUEST = re.compile(r"[A-Za-z0-9_-]{43}", re.ASCII)
PURGE_INTERVAL = 60
HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
log = logging.getLogger(__name__)


class CsrfRejected(Exception):
    """A cookie-authenticated write did not pass the browser checks."""


@dataclass(frozen=True, repr=False)
class Flow:
    verifier: str
    binding: bytes
    expires_at: float
    target: str


@dataclass(repr=False)
class Session:
    user_id: UUID
    binding: bytes
    tokens: SessionTokens
    access_expires_at: float
    csrf: str
    created: float
    last_seen: float
    lock: threading.Lock = field(default_factory=threading.Lock)

    def expired(self, now: float) -> bool:
        return now >= min(self.created + ABSOLUTE_TTL, self.last_seen + IDLE_TTL)

    def expiries(self) -> tuple[datetime, datetime]:
        expiry = self.created + ABSOLUTE_TTL
        return (
            datetime.fromtimestamp(expiry, UTC),
            datetime.fromtimestamp(min(expiry, self.last_seen + IDLE_TTL), UTC),
        )


def _digest(value: str) -> bytes:
    return hashlib.sha256(value.encode()).digest()


def _cookie(response: Response, name: str, value: str, ttl: int) -> None:
    response.set_cookie(name, value, max_age=ttl, path="/", secure=True, httponly=True, samesite="lax")


def clear_cookie(response: Response, name: str = COOKIE) -> None:
    response.delete_cookie(name, path="/", secure=True, httponly=True, samesite="lax")


class WebSessions:
    def __init__(
        self, auth: SupabaseAuth | None, app_url: str, base: str = "", clock: Callable[[], float] = time.time
    ) -> None:
        self.auth = auth
        self.app_url = app_url
        self.base = base
        self.clock = clock
        self._lock = threading.Lock()
        self._flows: dict[str, Flow] = {}
        self._sessions: dict[bytes, Session] = {}
        self._next_purge = 0.0

    def routes(self) -> list[Route]:
        return [Route(START_PATH, self.start), Route(CALLBACK_PATH, self.callback)]

    def _redirect(self, path: str) -> RedirectResponse:
        return RedirectResponse(f"{self.base}{path}", status_code=303, headers=HEADERS)

    async def start(self, request: Request) -> Response:
        if self.auth is None:
            return self._redirect("/sign-in?error=unavailable")
        state, binding = secrets.token_urlsafe(16), secrets.token_urlsafe(32)
        verifier, challenge = pkce_pair()
        now = self.clock()
        target = record_link(request.query_params)
        consent = request.query_params.getlist("consent")
        if len(consent) == 1 and CONSENT_REQUEST.fullmatch(consent[0]):
            target = f"/oauth/consent?req={consent[0]}"
        with self._lock:
            for key in [key for key, flow in self._flows.items() if flow.expires_at <= now]:
                del self._flows[key]
            if len(self._flows) >= MAX_PENDING:
                del self._flows[next(iter(self._flows))]
            self._flows[state] = Flow(verifier, _digest(binding), now + FLOW_TTL, target)
        url = self.auth.authorize_url(f"{self.app_url}{CALLBACK_PATH}?flow={state}", challenge)
        response = RedirectResponse(url, status_code=303, headers=HEADERS)
        _cookie(response, FLOW_COOKIE + state, binding, FLOW_TTL)
        return response

    async def callback(self, request: Request) -> Response:
        failed = self._redirect("/sign-in?error=failed")
        if self.auth is None:
            return self._redirect("/sign-in?error=unavailable")
        states, codes = request.query_params.getlist("flow"), request.query_params.getlist("code")
        if len(states) != 1 or not re.fullmatch(r"[A-Za-z0-9_-]{22}", states[0]):
            return failed
        state = states[0]
        name = FLOW_COOKIE + state
        presented = _digest(request.cookies.get(name, ""))
        with self._lock:
            flow = self._flows.get(state)
            if flow is None or not hmac.compare_digest(flow.binding, presented):
                return failed
            del self._flows[state]
        response = failed
        if flow.expires_at > self.clock() and len(codes) == 1 and codes[0]:
            try:
                tokens = await run_in_threadpool(self.auth.exchange_session, codes[0], flow.verifier)
                principal = await run_in_threadpool(self.auth.principal, tokens.access_token)
            except Unauthenticated:
                pass
            except NotEligible:
                response = self._redirect("/sign-in?error=not-eligible")
            except AuthUnavailable:
                response = self._redirect("/sign-in?error=unavailable")
            except Exception as error:
                log.error("web sign-in failed: %s", type(error).__name__)
                response = self._redirect("/sign-in?error=unavailable")
            else:
                cookie = self._issue(principal, tokens, request.cookies.get(COOKIE, ""))
                path = "/"
                if flow.target.startswith("/oauth/consent?req="):
                    response = RedirectResponse(flow.target, status_code=303, headers=HEADERS)
                elif flow.target:
                    kind, record = flow.target[1:].split("=", 1)
                    path = f"/records/{kind}/{record}"
                    response = self._redirect(path)
                else:
                    response = self._redirect(path)
                _cookie(response, COOKIE, cookie, ABSOLUTE_TTL)
        clear_cookie(response, name)
        return response

    def _issue(self, principal: Principal, tokens: SessionTokens, previous: str) -> str:
        cookie, csrf, now = secrets.token_urlsafe(32), secrets.token_urlsafe(32), self.clock()
        with self._lock:
            self._sessions.pop(_digest(previous), None)
            self._purge(now)
            if len(self._sessions) >= MAX_SESSIONS:
                oldest = min(self._sessions, key=lambda key: self._sessions[key].last_seen)
                del self._sessions[oldest]
            key = _digest(cookie)
            self._sessions[key] = Session(principal.user_id, key, tokens, now + tokens.expires_in, csrf, now, now)
        return cookie

    def _purge(self, now: float) -> None:
        for key in [key for key, session in self._sessions.items() if session.expired(now)]:
            del self._sessions[key]
        self._next_purge = now + PURGE_INTERVAL

    def _get(self, key: bytes) -> Session:
        with self._lock:
            now = self.clock()
            if now >= self._next_purge:
                self._purge(now)
            session = self._sessions.get(key)
            if session is not None and not session.expired(now):
                return session
            self._sessions.pop(key, None)
        raise Unauthenticated("web session expired or missing")

    def _remove(self, key: bytes, session: Session, everywhere: bool = False) -> None:
        with self._lock:
            if everywhere:
                for other in [key for key, other in self._sessions.items() if other.user_id == session.user_id]:
                    del self._sessions[other]
            else:
                self._sessions.pop(key, None)

    def _credentials(self, request: Request, form_csrf: str | None = None) -> tuple[bytes, Session]:
        key = _digest(request.cookies.get(COOKIE, ""))
        session = self._get(key)
        if request.method not in {"GET", "HEAD"}:
            content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            supplied = (request.headers.get("x-csrf-token", "") if form_csrf is None else form_csrf).encode()
            if (
                request.headers.getlist("origin") != [self.app_url]
                or request.headers.getlist("sec-fetch-site") not in ([], ["same-origin"])
                or (form_csrf is not None and content_type != "application/x-www-form-urlencoded")
                or (
                    form_csrf is None
                    and getattr(request.state, "has_body", False)
                    and content_type != "application/json"
                )
                or not hmac.compare_digest(supplied, session.csrf.encode())
            ):
                raise CsrfRejected
        return key, session

    def _access_token(self, auth: SupabaseAuth, key: bytes, session: Session) -> str:
        seen = session.tokens
        if session.access_expires_at - self.clock() <= REFRESH_WINDOW:
            with session.lock:
                self._get(key)
                if session.tokens is seen and session.access_expires_at - self.clock() <= REFRESH_WINDOW:
                    rotated = auth.refresh_session(seen.refresh_token)
                    self._get(key)
                    session.access_expires_at = self.clock() + rotated.expires_in
                    session.tokens = rotated
        return session.tokens.access_token

    def authenticate(self, request: Request, *, form_csrf: str | None = None) -> tuple[Principal, Session]:
        _, session = self._credentials(request, form_csrf)
        return self._live_principal(session, touch=request.headers.get("x-ebrain-background") != "1"), session

    def live_bindings(self, owner: UUID) -> set[bytes]:
        """Browser sessions of this account that still back remote credentials. Nothing is refreshed or extended."""
        with self._lock:
            now = self.clock()
            return {key for key, s in self._sessions.items() if s.user_id == owner and not s.expired(now)}

    def authenticate_remote(self, binding: bytes, owner: UUID) -> None:
        """Revalidate the authorizing session without extending its browser idle limit."""
        session = self._get(binding)
        if session.user_id != owner:
            raise Unauthenticated("web session account changed")
        self._live_principal(session)

    def _live_principal(self, session: Session, *, touch: bool = False) -> Principal:
        key = session.binding
        if self.auth is None:
            raise AuthUnavailable
        try:
            token = self._access_token(self.auth, key, session)
            principal = self.auth.principal(token)
            if principal.user_id != session.user_id:
                raise Unauthenticated("web session account changed")
        except AccountDisabled:
            self._remove(key, session, everywhere=True)
            raise
        except (Unauthenticated, NotEligible):
            self._remove(key, session)
            raise
        except (ValueError, TypeError, KeyError, AttributeError):
            raise AuthUnavailable("invalid principal response") from None
        with self._lock:
            now = self.clock()
            if self._sessions.get(key) is not session or session.expired(now):
                self._sessions.pop(key, None)
                raise Unauthenticated("web session ended")
            if touch:
                session.last_seen = max(session.last_seen, now)
        return principal

    def logout(
        self,
        request: Request,
        scope: Literal["local", "global"],
        *,
        revoke_connections: Callable[[UUID], None] | None = None,
    ) -> bool:
        key, session = self._credentials(request)
        if scope == "global" and revoke_connections is not None:
            revoke_connections(session.user_id)
        try:
            if self.auth is None:
                return False
            try:
                token = self._access_token(self.auth, key, session)
            except (AuthUnavailable, Unauthenticated):
                token = session.tokens.access_token
            return self.auth.logout(token, scope) and self.auth.token_refused(token)
        except AuthUnavailable:
            return False
        finally:
            self._remove(key, session, everywhere=scope == "global")
