"""The Streamable HTTP MCP app and its OAuth discovery and consent endpoints."""

import base64
import hmac
import re
from typing import Any, cast
from urllib.parse import unquote, urlencode, urlsplit

from anyio import to_thread
from mcp.server.auth.handlers.authorize import AuthorizationHandler
from mcp.server.auth.handlers.metadata import MetadataHandler
from mcp.server.auth.handlers.register import RegistrationHandler
from mcp.server.auth.handlers.revoke import RevocationHandler
from mcp.server.auth.handlers.token import TokenErrorResponse, TokenHandler
from mcp.server.auth.middleware.client_auth import AuthenticationError, ClientAuthenticator
from mcp.server.auth.provider import ProviderTokenVerifier
from mcp.server.auth.routes import build_metadata, cors_middleware
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.auth import OAuthClientInformationFull
from pydantic import TypeAdapter
from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route
from starlette.types import ASGIApp, Message

from ebrain import __version__
from ebrain.api.errors import MAX_SUBMISSION_BODY, ApiError, Guard, problem
from ebrain.auth.web_session import WebSessions
from ebrain.db import connections
from ebrain.db.access import Database
from ebrain.imports.guard import StorageGuard
from ebrain.mcp.tools import INSTRUCTIONS, register_tools
from ebrain.remote.consent import consent_route
from ebrain.remote.oauth import SCOPES, SUPPORTED_SCOPES, OAuthProvider, registration_ip, source_ip
from ebrain.remote.tools import RemoteBackend
from ebrain.settings import Settings

REMOTE_PATHS = frozenset(
    {
        "/mcp",
        "/authorize",
        "/register",
        "/token",
        "/revoke",
        "/oauth/consent",
        "/.well-known/oauth-authorization-server",
        "/.well-known/oauth-protected-resource/mcp",
    }
)
PKCE_VERIFIER = re.compile(r"[a-zA-Z0-9._~-]{43,128}", re.ASCII)


def _basic(request: Request) -> tuple[str, str] | None:
    scheme, _, payload = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "basic":
        return None
    try:
        key, secret = base64.b64decode(payload, validate=True).decode().split(":", 1)
    except (ValueError, UnicodeError):
        return None
    return unquote(key), unquote(secret)


class HashedClientAuth(ClientAuthenticator):
    def __init__(self, provider: OAuthProvider) -> None:
        super().__init__(provider)
        self.oauth = provider

    async def authenticate_request(self, request: Request) -> OAuthClientInformationFull:
        form = await request.form()
        client_id = form.get("client_id")
        invalid = AuthenticationError("Client authentication failed. Register the connection again.")
        if not isinstance(client_id, str) or len(client_id) > 100:
            raise invalid
        record = await self.oauth.client_record(client_id)
        if record is None:
            raise invalid
        client, stored = record
        basic = _basic(request)
        supplied = form.get("client_secret")
        method = client.token_endpoint_auth_method
        if method == "none" and stored is None and not supplied and not request.headers.get("authorization"):
            return client
        if method == "client_secret_basic" and basic and basic[0] == client_id and not supplied:
            supplied = basic[1]
        elif method != "client_secret_post" or request.headers.get("authorization"):
            raise invalid
        if not (stored and isinstance(supplied, str) and hmac.compare_digest(stored, connections.digest(supplied))):
            raise invalid
        return client


async def _form_request(request: Request, *, revoke: bool = False) -> Request:
    """Adapt optional RFC fields to the SDK handlers' required form keys."""
    form = await request.form()
    extra: dict[str, str] = {}
    basic = _basic(request)
    if basic and "client_id" not in form:
        extra["client_id"] = basic[0]
    if revoke and "client_secret" not in form:
        extra["client_secret"] = ""
    if not extra:
        return request
    body = urlencode([*[(key, str(value)) for key, value in form.multi_items()], *extra.items()]).encode()

    async def receive() -> Message:
        return {"type": "http.request", "body": body, "more_body": False}

    headers = Headers(scope=request.scope).mutablecopy()
    headers["content-type"] = "application/x-www-form-urlencoded"
    headers["content-length"] = str(len(body))
    return Request({**request.scope, "headers": headers.raw}, receive)


def _oauth_routes(provider: OAuthProvider, settings: Settings, auth: AuthSettings) -> list[Route]:
    registration = ClientRegistrationOptions(
        enabled=True, valid_scopes=SUPPORTED_SCOPES, default_scopes=SUPPORTED_SCOPES
    )
    metadata = build_metadata(auth.issuer_url, None, registration, RevocationOptions(enabled=True))
    metadata.token_endpoint_auth_methods_supported = ["none", "client_secret_post", "client_secret_basic"]
    metadata.revocation_endpoint_auth_methods_supported = metadata.token_endpoint_auth_methods_supported
    authorize = AuthorizationHandler(provider)
    registrar = RegistrationHandler(provider, registration)
    authenticator = HashedClientAuth(provider)
    tokenizer = TokenHandler(provider, authenticator)
    revoker = RevocationHandler(provider, authenticator)

    async def register(request: Request) -> Response:
        render = (urlsplit(settings.app_url).hostname or "").endswith(".onrender.com")
        bound = registration_ip.set(source_ip(request, render_proxy=render))
        try:
            await to_thread.run_sync(provider.require_writable)
            return await registrar.handle(request)
        except ApiError as error:
            return problem(error.status, error.code, error.title)
        except connections.RegistrationLimit:
            return JSONResponse(
                {"error": "temporarily_unavailable", "error_description": "Registration is busy. Try again later."},
                status_code=429,
                headers={"Retry-After": "3600"},
            )
        finally:
            registration_ip.reset(bound)

    async def token(request: Request) -> Response:
        form = await request.form()
        targets = form.getlist("resource")
        if targets and targets != [provider.resource]:
            error = TokenErrorResponse(error="invalid_target", error_description="Use the E-BRAIN MCP URL.")
            return cast(Response, tokenizer.response(error))
        if form.get("grant_type") == "authorization_code" and not PKCE_VERIFIER.fullmatch(
            str(form.get("code_verifier", ""))
        ):
            error = TokenErrorResponse(error="invalid_grant", error_description="Start the connection again.")
            return cast(Response, tokenizer.response(error))
        try:
            await to_thread.run_sync(provider.require_writable)
            return cast(Response, await tokenizer.handle(await _form_request(request)))
        except ApiError as error:
            return problem(error.status, error.code, error.title)

    async def revoke(request: Request) -> Response:
        return await revoker.handle(await _form_request(request, revoke=True))

    return [
        Route(
            "/.well-known/oauth-authorization-server",
            cors_middleware(MetadataHandler(metadata).handle, ["GET", "OPTIONS"]),
            methods=["GET", "OPTIONS"],
        ),
        Route("/authorize", authorize.handle, methods=["GET", "POST"]),
        Route("/register", cors_middleware(register, ["POST", "OPTIONS"]), methods=["POST", "OPTIONS"]),
        Route("/token", cors_middleware(token, ["POST", "OPTIONS"]), methods=["POST", "OPTIONS"]),
        Route("/revoke", cors_middleware(revoke, ["POST", "OPTIONS"]), methods=["POST", "OPTIONS"]),
    ]


def build_remote(settings: Settings, sessions: WebSessions, guard: StorageGuard) -> tuple[ASGIApp, MCPServer[Any]]:
    database = Database(settings.database)
    provider = OAuthProvider(database, guard, settings.app_url, settings.fingerprint_key)
    auth = TypeAdapter(AuthSettings).validate_python(
        {
            "issuer_url": settings.app_url,
            "resource_server_url": provider.resource,
            "required_scopes": SCOPES,
            "validate_token_resource": True,
        }
    )
    server: MCPServer[Any] = MCPServer(
        "ebrain",
        instructions=INSTRUCTIONS,
        version=__version__,
        log_level="WARNING",
        auth=auth,
        token_verifier=ProviderTokenVerifier(provider),
    )
    register_tools(server, RemoteBackend(database, guard, settings))
    netloc = urlsplit(settings.app_url).netloc
    app = server.streamable_http_app(
        stateless_http=True,
        json_response=True,
        max_request_body_size=MAX_SUBMISSION_BODY,
        transport_security=TransportSecuritySettings(allowed_hosts=[netloc], allowed_origins=[settings.app_url]),
    )
    app.routes.extend([*_oauth_routes(provider, settings, auth), consent_route(provider, sessions)])
    return Guard(app), server
