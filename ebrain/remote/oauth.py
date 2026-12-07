"""OAuth authorization for one MCP resource, using E-BRAIN's restricted database role."""

import ipaddress
import re
import secrets
import time
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from uuid import UUID

from anyio import to_thread
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    IdentityAssertionParams,
    RefreshToken,
    RegistrationError,
    TokenError,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from pydantic import AnyUrl, Field
from starlette.requests import Request

from ebrain.api.errors import ApiError
from ebrain.auth.supabase import AccountDisabled, AuthUnavailable, NotEligible, Unauthenticated
from ebrain.auth.web_session import WebSessions
from ebrain.db import connections
from ebrain.db.access import Database
from ebrain.imports.guard import StorageGuard
from ebrain.remote.labels import client_name, tool_label

SCOPES = ["ebrain"]
SUPPORTED_SCOPES = [*SCOPES, "offline_access"]
PENDING_TTL = 600
MAX_PENDING = 1000
registration_ip: ContextVar[str] = ContextVar("registration_ip", default="unknown")


def source_ip(request: Request, *, render_proxy: bool) -> str:
    local = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for", "").partition(",")[0].strip() if render_proxy else ""
    try:
        return str(ipaddress.ip_address(forwarded or local))
    except ValueError:
        return "unknown"


def allowed_redirect(uri: AnyUrl) -> bool:
    if uri.host is None or uri.username is not None or uri.password is not None or uri.fragment is not None:
        return False
    return uri.scheme == "https" or (uri.scheme == "http" and uri.host in ("localhost", "127.0.0.1", "[::1]"))


@dataclass(frozen=True)
class Pending:
    client_id: str
    label: str
    params: AuthorizationParams
    expires_at: float


class GrantAccessToken(AccessToken):
    grant: connections.Grant = Field(exclude=True, repr=False)
    web_binding: bytes | None = Field(exclude=True, repr=False)


class OAuthProvider:
    def __init__(
        self,
        database: Database,
        guard: StorageGuard,
        sessions: WebSessions,
        allows: Callable[[UUID], bool],
        ip_key: bytes | None = None,
    ) -> None:
        self.allows = allows
        self.database = database
        self.sessions = sessions
        self.guard = guard
        self.app_url = sessions.app_url
        self.resource = self.app_url + "/mcp"
        self._pending: dict[str, Pending] = {}
        self._ip_salt = ip_key.hex() if ip_key else secrets.token_hex(32)

    def require_writable(self) -> None:
        with self.database.transaction() as db:
            self.guard.require_writable(db)

    async def client_record(self, client_id: str) -> tuple[OAuthClientInformationFull, str | None] | None:
        row = await to_thread.run_sync(connections.client, self.database, client_id)
        if row is None:
            return None
        return OAuthClientInformationFull.model_validate(row[0]), row[1]

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        row = await self.client_record(client_id)
        return row[0] if row else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        assert client_info.client_id is not None
        redirects = client_info.redirect_uris or []
        if not redirects or len(redirects) > 10 or any(not allowed_redirect(uri) for uri in redirects):
            raise RegistrationError("invalid_redirect_uri", "Use HTTPS, or HTTP on a loopback address.")
        secret = client_info.client_secret
        name = client_name(client_info.client_name)
        # The SDK needs the registered protocol fields. Optional display metadata is discarded.
        info = client_info.model_dump(
            mode="json",
            include={
                "client_id",
                "client_id_issued_at",
                "client_secret_expires_at",
                "redirect_uris",
                "token_endpoint_auth_method",
                "grant_types",
                "response_types",
                "scope",
            },
        )
        info["client_name"] = name
        await to_thread.run_sync(
            connections.register_client,
            self.database,
            client_info.client_id,
            name,
            tool_label(name),
            [str(uri) for uri in redirects],
            info,
            connections.digest(secret) if secret else None,
            connections.digest(self._ip_salt + registration_ip.get()),
        )

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        assert client.client_id is not None
        if params.resource not in (None, self.resource):
            raise AuthorizeError("invalid_target", "Use the E-BRAIN MCP resource URL.")
        if params.scopes and not set(SCOPES).issubset(params.scopes):
            raise AuthorizeError("invalid_scope", "Request the ebrain scope and reconnect.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", params.code_challenge):
            raise AuthorizeError("invalid_request", "Provide an S256 PKCE challenge and reconnect.")
        now = time.monotonic()
        self._pending = {key: entry for key, entry in self._pending.items() if entry.expires_at > now}
        if len(self._pending) >= MAX_PENDING:
            raise AuthorizeError("temporarily_unavailable", "Some connections are still waiting. Try again shortly.")
        request_id = secrets.token_urlsafe(32)
        self._pending[request_id] = Pending(client.client_id, tool_label(client.client_name), params, now + PENDING_TTL)
        return f"{self.app_url}/oauth/consent?req={request_id}"

    def pending(self, request_id: str, *, consume: bool = False) -> Pending | None:
        entry = self._pending.pop(request_id, None) if consume else self._pending.get(request_id)
        return entry if entry and entry.expires_at > time.monotonic() else None

    def _load(self, raw: str, kind: connections.Kind) -> tuple[connections.TokenRow, connections.Grant | None] | None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", raw):
            return None
        token_hash = connections.digest(raw)
        with self.database.by_token(token_hash) as db:
            token = connections.token_row(db, token_hash, kind, self.resource)
            if token is None:
                return None
            grant = connections.active_grant(db, token.grant_id)
            return (token, grant) if kind == "CODE" or grant else None

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> AuthorizationCode | None:
        result = await to_thread.run_sync(self._load, authorization_code, "CODE")
        if result is None:
            return None
        token, _ = result
        if token.client_id != client.client_id or token.redirect_uri is None or token.code_challenge is None:
            return None
        return AuthorizationCode(
            code=authorization_code,
            client_id=token.client_id,
            scopes=token.scopes,
            expires_at=token.expires_at.timestamp(),
            code_challenge=token.code_challenge,
            redirect_uri=AnyUrl(token.redirect_uri),
            redirect_uri_provided_explicitly=bool(token.redirect_explicit),
            resource=token.resource,
            subject=str(token.user_id),
        )

    def _check_owner(self, user_id: UUID, binding: bytes | None) -> bool:
        # Refused without revoking: the allowlist is a temporary gate for controlled testing.
        if binding is None or not self.allows(user_id):
            return False
        try:
            self.sessions.authenticate_remote(binding, user_id)
        except AccountDisabled:
            connections.revoke_all(self.database, user_id)
            return False
        except (Unauthenticated, NotEligible):
            connections.revoke_binding(self.database, user_id, binding)
            return False
        return True

    def _verified_exchange(
        self, raw: str, kind: connections.Kind, client_id: str, label: str, scopes: list[str] | None
    ) -> tuple[str, str, list[str]]:
        found = self._load(raw, kind)
        if (
            found is None
            or found[0].client_id != client_id
            or not self._check_owner(found[0].user_id, found[0].web_binding)
        ):
            raise connections.InvalidCredential
        return connections.exchange(self.database, raw, kind, client_id, label, self.resource, scopes)

    async def _exchange(
        self, client: OAuthClientInformationFull, raw: str, kind: connections.Kind, scopes: list[str] | None = None
    ) -> OAuthToken:
        assert client.client_id is not None
        if scopes is not None and not set(SCOPES).issubset(scopes):
            raise TokenError("invalid_scope", "Request the ebrain scope and reconnect.")
        try:
            access, refresh, granted_scopes = await to_thread.run_sync(
                self._verified_exchange,
                raw,
                kind,
                client.client_id,
                tool_label(client.client_name),
                scopes,
            )
        except AuthUnavailable:
            raise ApiError(503, "AUTH_UNAVAILABLE", "Account status could not be checked. Retry.") from None
        except connections.InvalidCredential:
            raise TokenError("invalid_grant", "The connection expired or was revoked. Connect again.") from None
        return OAuthToken(
            access_token=access,
            refresh_token=refresh,
            expires_in=connections.ACCESS_TTL,
            scope=" ".join(granted_scopes),
        )

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode
    ) -> OAuthToken:
        return await self._exchange(client, authorization_code.code, "CODE")

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str) -> RefreshToken | None:
        result = await to_thread.run_sync(self._load, refresh_token, "REFRESH")
        if result is None or result[0].client_id != client.client_id:
            return None
        token, _ = result
        return RefreshToken(
            token=refresh_token,
            client_id=token.client_id,
            scopes=token.scopes,
            expires_at=int(token.expires_at.timestamp()),
            resource=token.resource,
            subject=str(token.user_id),
        )

    async def exchange_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]
    ) -> OAuthToken:
        return await self._exchange(client, refresh_token.token, "REFRESH", scopes)

    async def load_access_token(self, token: str) -> GrantAccessToken | None:
        result = await to_thread.run_sync(self._load, token, "ACCESS")
        if result is None:
            return None
        row, grant = result
        if grant is None:
            return None
        return GrantAccessToken(
            token=token,
            client_id=row.client_id,
            scopes=row.scopes,
            expires_at=int(row.expires_at.timestamp()),
            resource=row.resource,
            subject=str(row.user_id),
            grant=grant,
            web_binding=row.web_binding,
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        access = await self.load_access_token(token)
        if access is not None:
            try:
                if await to_thread.run_sync(self._check_owner, access.grant.principal.user_id, access.web_binding):
                    return access
            except AuthUnavailable:
                pass  # Refuse access without revoking credentials during a provider outage.
        return None

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        def revoke() -> None:
            token_hash = connections.digest(token.token)
            kind: connections.Kind = "ACCESS" if isinstance(token, AccessToken) else "REFRESH"
            with self.database.by_token(token_hash) as db:
                row = connections.token_row(db, token_hash, kind, self.resource)
                if row and row.grant_id and row.client_id == token.client_id:
                    connections.revoke_grant(db, row.grant_id)

        await to_thread.run_sync(revoke)

    async def exchange_identity_assertion(
        self, client: OAuthClientInformationFull, params: IdentityAssertionParams
    ) -> OAuthToken:
        raise TokenError("unsupported_grant_type", "Connect using the authorization code flow.")
