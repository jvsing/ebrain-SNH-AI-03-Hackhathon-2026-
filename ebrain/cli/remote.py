"""The two servers the tool talks to: the E-BRAIN API and the authentication project.

Redirects are never followed, so a token is only ever sent to the address that was checked. Loopback
addresses bypass any proxy from the environment.
"""

import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ValidationError

from ebrain.auth.supabase import PROVIDER
from ebrain.contracts import views as v

from .errors import CliError, LoginRequired, Unavailable, clean

LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})
TIMEOUT = httpx.Timeout(100.0, connect=20.0)  # a sleeping free instance takes about a minute to wake


def _address(text: str, what: str) -> httpx.URL:
    try:
        url = httpx.URL(text.strip())
    except (httpx.InvalidURL, ValueError):
        raise CliError(f"{what} is not a web address.") from None
    if url.scheme not in ("http", "https") or not url.host or url.userinfo or url.query or url.fragment:
        raise CliError(f"{what} must look like https://host, without user, query or fragment.")
    if url.scheme == "http" and url.host not in LOOPBACK:
        raise CliError(f"{what} must use https. Plain http is accepted only for this computer (127.0.0.1).")
    return url


def normalize_server(text: str) -> str:
    url = _address(text, "The server address")
    if url.path not in ("", "/"):
        raise CliError("Give the server address without a path, for example https://ebrain.example.com")
    return f"{url.scheme}://{url.netloc.decode('ascii')}"


def _client(base: str) -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT, follow_redirects=False, trust_env=httpx.URL(base).host not in LOOPBACK)


def send(
    base: str,
    method: str,
    path: str,
    *,
    headers: Mapping[str, str] | None = None,
    params: Mapping[str, str | int] | None = None,
    json: Any = None,
) -> httpx.Response:
    try:
        with _client(base) as http:
            return http.request(
                method, base + path, headers=dict(headers or {}), params=dict(params) if params else None, json=json
            )
    except (httpx.ConnectError, httpx.ConnectTimeout):
        raise Unavailable(f"Could not reach {base}. Nothing was sent.") from None
    except httpx.HTTPError:
        raise Unavailable(f"{base} did not answer. It is not known whether the request arrived.") from None


# E-BRAIN API


def api_error(response: httpx.Response, agent: str, server: str) -> CliError:
    """A refusal of the API, as an instruction the reader can act on."""
    try:
        problem = v.Problem.model_validate_json(response.content)
    except ValidationError:
        problem = None
    code = clean(problem.code) if problem else ""
    title = clean(problem.title) if problem else ""
    again = f"ebrain login --server {server} --agent {agent}"
    status = response.status_code
    if status == 401:
        return LoginRequired(session_ended(agent, server))
    if status == 403:
        return CliError("This account cannot use the pilot. It needs exactly one verified GitHub identity.")
    if code == "NOTICE_ACKNOWLEDGMENT_REQUIRED":
        return LoginRequired(f"The pilot notice must be acknowledged again. Log in again: {again}")
    if status == 404 and problem:
        return CliError("Unavailable: no such record in your workspace.")
    if status == 429 or status >= 500:
        return Unavailable(f"The service cannot do this right now (HTTP {status} {code}). Try again shortly.")
    if problem:
        return CliError(f"{title} [{code}, {clean(problem.request_id)}]")
    return CliError(f"The server answered in an unexpected way (HTTP {status}).")


def session_ended(agent: str, server: str) -> str:
    return (
        f"The E-BRAIN session for {agent} is no longer valid (signed out, revoked, expired or the account "
        f"disabled). Log in again: ebrain login --server {server} --agent {agent}"
    )


def parse[M: BaseModel](response: httpx.Response, model: type[M]) -> M:
    try:
        return model.model_validate_json(response.content)
    except ValidationError:
        raise CliError("The server answered in an unexpected form, so nothing is shown.") from None


def client_config(server: str) -> v.ClientConfig:
    response = send(server, "GET", "/api/v1/client-config")
    if response.status_code != 200:
        raise Unavailable(f"{server} does not offer sign-in for this tool (HTTP {response.status_code}).")
    config = parse(response, v.ClientConfig)  # refuses a privileged key
    supabase = _address(config.supabase_url, "The authentication address given by the server")
    if supabase.scheme == "http" and httpx.URL(server).host not in LOOPBACK:
        raise CliError("The server gave an authentication address without https.")
    return config.model_copy(update={"supabase_url": config.supabase_url.rstrip("/")})


def notice(server: str) -> v.NoticeView:
    response = send(server, "GET", "/api/v1/notice")
    if response.status_code != 200:
        raise Unavailable(f"The pilot notice could not be read (HTTP {response.status_code}). Nothing was started.")
    return parse(response, v.NoticeView)


# authentication project


@dataclass(frozen=True)
class Session:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_at: int


class SessionEnded(Exception):
    """The authentication server refused: the session or code is not usable."""


class AuthServer:
    def __init__(self, supabase_url: str, publishable_key: str) -> None:
        self.base = f"{supabase_url.rstrip('/')}/auth/v1"
        self._key = publishable_key

    def authorize_url(self, redirect_to: str, challenge: str) -> str:
        query = {
            "provider": PROVIDER,
            "redirect_to": redirect_to,
            "code_challenge": challenge,
            "code_challenge_method": "s256",
        }
        return f"{self.base}/authorize?{urlencode(query)}"

    def _post(self, path: str, token: str | None = None, body: Any = None) -> httpx.Response:
        headers = {"apikey": self._key}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        response = send(self.base, "POST", path, headers=headers, json=body)
        if response.status_code >= 500 or response.status_code == 429:
            raise Unavailable(f"The sign-in service cannot answer now (HTTP {response.status_code}). Try again.")
        return response

    def _session(self, response: httpx.Response) -> Session:
        if response.status_code in (400, 401, 403, 404, 422):
            raise SessionEnded()
        try:
            body = response.json()
            access, refresh, lifetime = body["access_token"], body["refresh_token"], int(body["expires_in"])
            if response.status_code != 200 or not isinstance(access, str) or not isinstance(refresh, str):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            raise Unavailable("The sign-in service answered in an unexpected form.") from None
        return Session(access, refresh, int(time.time()) + lifetime)

    def exchange(self, code: str, verifier: str) -> Session:
        return self._session(self._post("/token?grant_type=pkce", body={"auth_code": code, "code_verifier": verifier}))

    def refresh(self, refresh_token: str) -> Session:
        """Rotates: the given token is spent once this succeeds."""
        return self._session(self._post("/token?grant_type=refresh_token", body={"refresh_token": refresh_token}))

    def sign_out(self, access_token: str) -> bool:
        """Ends this session only, so the other agent connection keeps its own. False: not accepted."""
        return self._post("/logout?scope=local", token=access_token).is_success
