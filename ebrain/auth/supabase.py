"""Who is calling (D-54, D-59, D-62).

A valid signature is not a live session: every call also asks the auth server, with the caller's own
token. An account is admitted only with exactly one identity, from GitHub, marked verified. Anything
that cannot be confirmed is refused.
"""

import base64
import hashlib
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlencode
from uuid import UUID

import httpx
import jwt

from ebrain.settings import AuthSettings

PROVIDER = "github"
ALGORITHMS = ["ES256", "RS256"]  # asymmetric only: no shared signing secret is ever configured
TIMEOUT = 10.0


class Unauthenticated(Exception):
    """No valid, live session."""


class AccountDisabled(Unauthenticated):
    """Supabase confirms the account itself is banned or deleted."""


class NotEligible(Exception):
    """A live session on an account this delivery does not admit (D-59)."""


def _refusal(response: httpx.Response, message: str) -> Unauthenticated:
    try:
        detail = response.json()
    except ValueError:
        detail = {}
    if isinstance(detail, dict) and (detail.get("error_code") or detail.get("code")) in (
        "user_banned",
        "user_not_found",
    ):
        return AccountDisabled("account disabled")
    return Unauthenticated(message)


class AuthUnavailable(Exception):
    """The auth server could not be asked. Callers fail closed."""


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    github_login: str
    session_id: str
    signed_in_at: int


@dataclass(frozen=True)
class SessionTokens:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_in: int


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def _epoch(stamp: str) -> float:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


class SupabaseAuth:
    def __init__(
        self,
        settings: AuthSettings,
        http: httpx.Client | None = None,
        signing_key: Callable[[str], Any] | None = None,
    ) -> None:
        self.settings = settings
        self.http = http or httpx.Client(timeout=TIMEOUT)
        self.base = f"{settings.supabase_url}/auth/v1"
        if signing_key is None:
            jwks = jwt.PyJWKClient(f"{self.base}/.well-known/jwks.json", cache_keys=True, timeout=int(TIMEOUT))
            signing_key = lambda token: jwks.get_signing_key_from_jwt(token).key  # noqa: E731
        self.signing_key = signing_key

    def authorize_url(self, redirect_to: str, challenge: str) -> str:
        query = {
            "provider": PROVIDER,
            "redirect_to": redirect_to,
            "code_challenge": challenge,
            "code_challenge_method": "s256",
        }
        return f"{self.base}/authorize?{urlencode(query)}"

    def _send(self, method: str, path: str, token: str | None = None, **kwargs: Any) -> httpx.Response:
        headers = {"apikey": self.settings.publishable_key}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            response = self.http.request(method, self.base + path, headers=headers, **kwargs)
        except httpx.HTTPError as exc:
            raise AuthUnavailable(type(exc).__name__) from exc
        if response.status_code >= 500 or response.status_code == 429:
            raise AuthUnavailable(str(response.status_code))
        return response

    def exchange_code(self, code: str, verifier: str) -> str:
        response = self._send("POST", "/token?grant_type=pkce", json={"auth_code": code, "code_verifier": verifier})
        if response.status_code != 200:
            raise Unauthenticated("code exchange refused")
        return str(response.json()["access_token"])

    def _session_tokens(self, grant: str, body: dict[str, str]) -> SessionTokens:
        response = self._send("POST", f"/token?grant_type={grant}", json=body)
        if response.status_code != 200:
            raise _refusal(response, "session exchange refused")
        try:
            payload = response.json()
            access, refresh, lifetime = payload["access_token"], payload["refresh_token"], payload["expires_in"]
        except (ValueError, KeyError, TypeError):
            raise AuthUnavailable("invalid session response") from None
        if not isinstance(access, str) or not access or not isinstance(refresh, str) or not refresh:
            raise AuthUnavailable("invalid session tokens")
        if type(lifetime) is not int or lifetime < 1:
            raise AuthUnavailable("invalid session lifetime")
        return SessionTokens(access, refresh, lifetime)

    def exchange_session(self, code: str, verifier: str) -> SessionTokens:
        return self._session_tokens("pkce", {"auth_code": code, "code_verifier": verifier})

    def refresh_session(self, refresh_token: str) -> SessionTokens:
        return self._session_tokens("refresh_token", {"refresh_token": refresh_token})

    def logout(self, token: str, scope: Literal["local", "global"]) -> bool:
        return self._send("POST", f"/logout?scope={scope}", token).is_success

    def token_refused(self, token: str) -> bool:
        """Confirm the old token was refused by the provider itself."""
        return self._send("GET", "/user", token).status_code in (401, 403)

    def verify_claims(self, token: str) -> dict[str, Any]:
        """Signature, issuer, audience and expiry. This alone never admits a caller."""
        try:
            if jwt.get_unverified_header(token).get("alg") not in ALGORITHMS:
                raise Unauthenticated("algorithm not accepted")
            claims: dict[str, Any] = jwt.decode(
                token,
                self.signing_key(token),
                algorithms=ALGORITHMS,
                audience="authenticated",
                issuer=self.settings.issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as exc:
            raise AuthUnavailable("signing keys unavailable") from exc
        except jwt.PyJWTError as exc:
            raise Unauthenticated(type(exc).__name__) from exc
        return claims

    def principal(self, token: str) -> Principal:
        claims = self.verify_claims(token)
        response = self._send("GET", "/user", token)
        if response.status_code != 200:
            raise _refusal(response, "no live session")
        user = response.json()
        if user.get("id") != claims["sub"]:
            raise Unauthenticated("session does not match the token")
        banned = user.get("banned_until")
        if user.get("deleted_at") or (banned and _epoch(banned) > time.time()):
            raise AccountDisabled("account disabled")
        signed_in = [m["timestamp"] for m in claims.get("amr", []) if m.get("method") == "oauth"]
        if not signed_in or user.get("is_anonymous"):
            raise Unauthenticated("not an OAuth sign-in")
        identities = user.get("identities") or []
        if len(identities) != 1:
            raise NotEligible("the account needs exactly one identity")
        identity = identities[0]
        data = identity.get("identity_data") or {}
        login = data.get("user_name") or data.get("preferred_username")
        if identity.get("provider") != PROVIDER or data.get("email_verified") is not True or not login:
            raise NotEligible("the account needs one verified GitHub identity")
        return Principal(UUID(claims["sub"]), str(login), str(claims.get("session_id", "")), int(max(signed_in)))

    def sign_out(self, token: str) -> None:
        self._send("POST", "/logout?scope=local", token)
