"""The API, mounted under /api: the operations of the deadline MVP contract (ebrain.contracts.api).

Every private operation acts only on the workspace of the verified principal. No operation accepts an owner
or workspace identifier.
"""

import time
from collections.abc import Callable
from contextlib import AbstractContextManager, suppress
from datetime import UTC, datetime
from functools import partial
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError
from starlette.exceptions import HTTPException
from starlette.responses import Response

from ebrain import __version__
from ebrain.auth.supabase import AuthUnavailable, NotEligible, Principal, Unauthenticated
from ebrain.auth.web_session import COOKIE, CsrfRejected, Session, WebSessions, clear_cookie
from ebrain.contracts import views
from ebrain.contracts.engine import WorkspaceState
from ebrain.contracts.graph import GraphPayload
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import AgentKind, ClaimStatus
from ebrain.db import connections, health, store
from ebrain.db.access import Database, DatabaseUnavailable, NoticeRequired, Workspace
from ebrain.imports import save as import_save
from ebrain.imports import store as import_store
from ebrain.imports.guard import StorageGuard
from ebrain.runtime import Runtime
from ebrain.setup_info import setup_info

from . import demo, imports, mesh, notice, present, resolve, service
from .errors import ApiError, Guard, not_found, problem

bearer = HTTPBearer(auto_error=False)


def _handlers(api: FastAPI) -> None:
    @api.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError) -> JSONResponse:
        response = problem(exc.status, exc.code, exc.title)
        if exc.discard_cookie:
            clear_cookie(response)
        return response

    @api.exception_handler(NoticeRequired)
    async def _notice(request: Request, exc: NoticeRequired) -> JSONResponse:
        return problem(409, "NOTICE_ACKNOWLEDGMENT_REQUIRED", "Acknowledge the current notice first.")

    @api.exception_handler(DatabaseUnavailable)
    async def _database(request: Request, exc: DatabaseUnavailable) -> JSONResponse:
        return problem(503, "DATABASE_UNAVAILABLE", "Storage is unavailable. Retry.")

    @api.exception_handler(RequestValidationError)
    async def _invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return problem(422, "INVALID_REQUEST", "The request is not valid.")  # never echoes the input

    @api.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException) -> Response:
        if exc.status_code == 404:  # no such operation: deliberately not a contract Problem
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        return problem(exc.status_code, "REQUEST_REFUSED", "The request cannot be handled.")


def create_api(runtime: Runtime, sessions: WebSessions | None = None, storage: StorageGuard | None = None) -> FastAPI:
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.add_middleware(Guard)
    _handlers(api)
    database = Database(runtime.settings.database)
    guard = storage or StorageGuard(runtime.settings)
    web = sessions if sessions is not None else WebSessions(runtime.auth, runtime.settings.app_url)

    next_purge = 0.0

    def web_error(error: Exception) -> ApiError:
        if isinstance(error, Unauthenticated):
            return ApiError(401, "UNAUTHENTICATED", "Sign in again.", discard_cookie=True)
        if isinstance(error, NotEligible):
            return ApiError(403, "ACCOUNT_NOT_ELIGIBLE", "This account cannot use this pilot.", discard_cookie=True)
        if isinstance(error, CsrfRejected):
            return ApiError(403, "CSRF_REJECTED", "The request could not be confirmed. Check your session again.")
        return ApiError(503, "AUTH_UNAVAILABLE", "The session could not be confirmed. Retry.")

    def browser_session(request: Request) -> tuple[Principal, Session]:
        if "authorization" in request.headers:
            raise ApiError(401, "UNAUTHENTICATED", "Sign in through the website first.")
        try:
            return web.authenticate(request)
        except (Unauthenticated, NotEligible, CsrfRejected, AuthUnavailable) as error:
            raise web_error(error) from None

    def principal(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> Principal:
        if "authorization" not in request.headers and COOKIE in request.cookies:
            return browser_session(request)[0]
        if runtime.auth is None:
            raise ApiError(503, "NOT_CONFIGURED", "Sign-in is not configured.")
        if credentials is None:
            raise ApiError(401, "UNAUTHENTICATED", "Sign in first.")
        try:
            return runtime.auth.principal(credentials.credentials)
        except Unauthenticated:
            raise ApiError(401, "UNAUTHENTICATED", "Sign in again.") from None
        except NotEligible:
            raise ApiError(403, "ACCOUNT_NOT_ELIGIBLE", "This account cannot use this pilot.") from None
        except AuthUnavailable:
            raise ApiError(503, "AUTH_UNAVAILABLE", "The session could not be confirmed. Retry.") from None

    Caller = Annotated[Principal, Depends(principal)]

    def me(caller: Principal) -> views.Me:
        identity = database.identity(caller)
        acknowledged = identity.notice_version == notice.NOTICE_VERSION and identity.workspace_id is not None
        return views.Me(
            user_id=caller.user_id,
            github_login=caller.github_login,
            notice_acknowledged=acknowledged,
            workspace_id=identity.workspace_id if acknowledged else None,
        )

    @api.get("/health", operation_id="getHealth")
    def get_health() -> views.Health:
        nonlocal next_purge
        # The free stack has no scheduler: the host's own health check keeps expired staged text from lingering.
        if runtime.settings.import_enabled and database.configured and time.monotonic() >= next_purge:
            next_purge = time.monotonic() + 600
            with suppress(DatabaseUnavailable):
                import_store.purge_expired(database)
        return views.Health(status="ok", version=__version__)

    @api.get("/ready", operation_id="getReadiness", response_model=views.Readiness)
    def get_ready() -> JSONResponse:
        state, baseline = health.check(runtime.settings.database)
        storage_state: Literal["ok", "paused", "warning", "full", "unavailable"] = "unavailable"
        if state == "ok" and baseline == health.SCHEMA_BASELINE:
            try:
                with database.transaction() as db:
                    storage_state = guard.state(db)
            except DatabaseUnavailable:
                pass
        body = views.Readiness(
            sign_in="ok" if runtime.auth else "not_configured",
            database=state,
            schema_baseline=baseline,
            storage=storage_state,
        )
        ready = runtime.auth is not None and storage_state != "unavailable"
        return JSONResponse(body.model_dump(), status_code=200 if ready else 503)

    @api.get("/v1/notice", operation_id="getNotice")
    def get_notice() -> views.NoticeView:
        return notice.current()

    @api.get("/v1/client-config", operation_id="getClientConfig", response_model_exclude_unset=True)
    def get_client_config(include_features: bool = False) -> views.ClientConfig:
        """Public values only; the model itself refuses a privileged key."""
        if runtime.auth is not None:
            public = runtime.auth.settings
            try:
                config = views.ClientConfig(supabase_url=public.supabase_url, publishable_key=public.publishable_key)
                if include_features:
                    config.features = views.Features(
                        remote_mcp=runtime.settings.remote_mcp,
                        verified_tools=list(runtime.settings.verified_tools),
                        **{"import": runtime.settings.import_enabled},
                    )
                    config.mcp_url = f"{runtime.settings.app_url}/mcp" if runtime.settings.remote_mcp else None
                return config
            except ValidationError:
                pass  # never answered, and never described: the error would carry the value
        raise ApiError(503, "NOT_CONFIGURED", "Sign-in is not configured.")

    @api.get("/v1/me", operation_id="getMe")
    def get_me(caller: Caller) -> views.Me:
        return me(caller)

    @api.get("/v1/session", operation_id="getWebSession")
    def get_session(request: Request) -> views.SessionView:
        caller, session = browser_session(request)
        expires_at, idle_expires_at = session.expiries()
        return views.SessionView(
            me=me(caller), csrf_token=session.csrf, expires_at=expires_at, idle_expires_at=idle_expires_at
        )

    def end_session(request: Request, scope: Literal["local", "global"]) -> JSONResponse:
        if "authorization" in request.headers:
            raise ApiError(401, "UNAUTHENTICATED", "Sign in through the website first.")
        try:
            revoke = partial(connections.revoke_all, database) if database.configured else None
            confirmed = web.logout(request, scope, revoke_connections=revoke)
        except (Unauthenticated, CsrfRejected) as error:
            raise web_error(error) from None
        response = JSONResponse(views.LogoutResult(confirmed=confirmed).model_dump())
        clear_cookie(response)
        return response

    @api.post("/v1/session/logout", operation_id="logoutWebSession", response_model=views.LogoutResult)
    def logout_session(request: Request) -> JSONResponse:
        return end_session(request, "local")

    @api.post("/v1/session/logout-all", operation_id="logoutAllSessions", response_model=views.LogoutResult)
    def logout_all(request: Request) -> JSONResponse:
        return end_session(request, "global")

    @api.get("/v1/setup", operation_id="getSetup")
    def get_setup(caller: Caller) -> views.SetupInfo:
        return setup_info(runtime.settings.app_url)

    @api.get("/v1/agents/status", operation_id="getAgentStatus")
    def get_agent_status(caller: Caller) -> views.AgentStatusList:
        with database.workspace(caller, notice.NOTICE_VERSION) as ws:
            status = store.agent_status(ws)
        return views.AgentStatusList(
            items=[
                views.AgentStatus(agent_kind=kind, session_count=count, last_received_at=latest)
                for kind in (AgentKind.CLAUDE_CODE, AgentKind.CODEX)
                for count, latest in (status.get(kind, (0, None)),)
            ],
            server_time=datetime.now(UTC),
        )

    @api.post("/v1/me/notice", operation_id="acknowledgeNotice")
    def acknowledge_notice(caller: Caller, body: views.AcknowledgeNotice) -> views.Me:
        if body.version != notice.NOTICE_VERSION:
            raise ApiError(409, "NOTICE_ACKNOWLEDGMENT_REQUIRED", "The notice changed. Read the current version.")
        with database.transaction(caller.user_id) as db:
            guard.require_writable(db)
        database.acknowledge(caller, notice.NOTICE_VERSION)
        return me(caller)

    if runtime.settings.remote_mcp:

        @api.get("/v1/connections", operation_id="listConnections")
        def list_connections(caller: Caller) -> views.ConnectionList:
            with database.workspace(caller, notice.NOTICE_VERSION) as ws:
                return views.ConnectionList(items=connections.list_grants(ws, web.live_bindings(caller.user_id)))

        @api.delete("/v1/connections/{grant_id}", operation_id="disconnectConnection", status_code=204)
        def disconnect_connection(caller: Caller, grant_id: UUID) -> Response:
            with database.workspace(caller, notice.NOTICE_VERSION) as ws:
                if not connections.revoke_grant(ws.db, grant_id):
                    raise not_found()
            return Response(status_code=204)

    _memory_routes(api, runtime, database, principal, guard)
    return api


def _memory_routes(
    api: FastAPI, runtime: Runtime, database: Database, principal: Callable[..., Principal], guard: StorageGuard
) -> None:
    """Every one of these answers 409 NOTICE_ACKNOWLEDGMENT_REQUIRED until the current notice is acknowledged."""
    Caller = Annotated[Principal, Depends(principal)]

    def own(caller: Principal, *, write: bool = False) -> AbstractContextManager[Workspace]:
        return database.workspace(caller, notice.NOTICE_VERSION, write=write)

    def state_of(caller: Principal) -> WorkspaceState:
        with own(caller) as ws:
            return store.load_state(ws)

    def records_of(caller: Principal) -> present.Records:
        state = state_of(caller)
        return present.Records(state, present.read_clock(state))

    def fingerprint_key() -> bytes:
        """Fails closed: there is no fallback key (BR-020)."""
        key = runtime.settings.fingerprint_key
        if not key:
            raise ApiError(503, "NOT_CONFIGURED", "Submission and Forget are not configured.")
        return key

    @api.post("/v1/submissions", operation_id="submit")
    def submit(caller: Caller, body: Submission) -> views.SubmissionResult:
        if body.session.agent_kind in (AgentKind.MCP, AgentKind.IMPORT) or body.session.agent_label is not None:
            raise ApiError(422, "INVALID_REQUEST", "Use the connected tool or import to save this session.")
        with own(caller, write=not body.dry_run) as ws:
            if not body.dry_run:
                guard.require_writable(ws.db)
            return service.submit(ws, body, fingerprint_key()).result

    @api.get("/v1/memories", operation_id="listMemories")
    def list_memories(
        caller: Caller,
        q: Annotated[str | None, Query(max_length=200)] = None,
        project: str | None = None,
        status: ClaimStatus | None = None,
        valid_at: datetime | None = None,
        known_at: datetime | None = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 100,
    ) -> views.MemoryList:
        return service.memory_list(
            state_of(caller),
            q=q,
            project=project,
            status=status,
            valid_at=valid_at,
            known_at=known_at,
            limit=limit,
        )

    @api.get("/v1/memories/{memory_id}", operation_id="getMemory")
    def get_memory(caller: Caller, memory_id: UUID) -> views.MemoryDetail:
        found = present.memory_detail(records_of(caller), memory_id)
        if found is None:
            raise not_found()
        return found

    @api.post("/v1/ask", operation_id="ask")
    def ask(caller: Caller, body: views.AskRequest) -> views.AskResult:
        with own(caller) as ws:
            guard.require_writable(ws.db)
            return service.ask(ws, body)

    @api.get("/v1/context", operation_id="getContext")
    def get_context(
        caller: Caller, project: str | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 50
    ) -> views.ContextPack:
        return service.context_pack(state_of(caller), project, limit)

    @api.get("/v1/evidence/{snapshot_id}", operation_id="getEvidence", response_model=views.Snapshot)
    def get_evidence(request: Request, caller: Caller, snapshot_id: UUID, agent_labels: bool = False) -> Response:
        with own(caller) as ws:
            snapshot = service.snapshot(ws, snapshot_id)
        if agent_labels or "authorization" not in request.headers:
            return JSONResponse(snapshot.model_dump(mode="json"))
        # Installed stdio clients strictly validate the original evidence shape and agent enum.
        payload = snapshot.model_dump(mode="json")
        for item in payload["items"]:
            evidence = item["evidence"]
            if evidence is not None:
                evidence.pop("agent_label", None)
                if evidence["agent_kind"] == AgentKind.MCP:
                    evidence["agent_kind"] = AgentKind.WEB.value
        return JSONResponse(payload)

    @api.get("/v1/conflicts", operation_id="listConflicts")
    def list_conflicts(caller: Caller, project: str | None = None) -> views.ConflictList:
        service.require_storable(project or "")
        return present.conflicts(records_of(caller), project)

    @api.post("/v1/conflicts/resolve", operation_id="resolveConflict")
    def resolve_conflict(request: Request, caller: Caller, body: views.ResolveRequest) -> views.ResolveResult:
        if "authorization" in request.headers:
            raise ApiError(403, "WEBSITE_ONLY", "Only you can decide a conflict, on the website.")
        with own(caller, write=not body.dry_run) as ws:
            return resolve.resolve(ws, body, fingerprint_key())

    @api.get("/v1/sessions", operation_id="listSessions")
    def list_sessions(
        caller: Caller, project: str | None = None, limit: Annotated[int, Query(ge=1, le=200)] = 100
    ) -> views.SessionList:
        service.require_storable(project or "")
        return present.session_list(records_of(caller), project, limit)

    @api.get("/v1/sessions/{session_id}", operation_id="getSession")
    def get_session(caller: Caller, session_id: UUID) -> views.SessionDetail:
        found = present.session_detail(records_of(caller), session_id)
        if found is None:
            raise not_found()
        return found

    @api.post("/v1/forget/preview", operation_id="previewForget")
    def preview_forget(caller: Caller, body: views.ForgetRequest) -> views.ForgetPreview:
        state = state_of(caller)
        fingerprint_key()
        return service.preview_forget(state, body)

    @api.post("/v1/forget/confirm", operation_id="confirmForget")
    def confirm_forget(caller: Caller, body: views.ForgetConfirm) -> views.ForgetReceipt:
        with own(caller, write=True) as ws:
            receipt = service.confirm_forget(ws, body, fingerprint_key())
            if runtime.settings.import_enabled:
                import_save.drop_forgotten(ws, fingerprint_key())
            return receipt

    @api.get("/v1/graph", operation_id="getGraph")
    def get_graph(
        caller: Caller,
        project: str | None = None,
        include_evidence: bool = False,
        limit: Annotated[int, Query(ge=1, le=1000)] = 400,
        grouping: Literal["project", "source"] = "project",
        pin: Annotated[list[UUID], Query(max_length=10)] = [],  # noqa: B006
    ) -> GraphPayload:
        service.require_storable(project or "")
        builder = mesh.build_sources if grouping == "source" else mesh.build
        return builder(records_of(caller), project, include_evidence, limit, pin)

    if runtime.settings.import_enabled:
        imports.register(api, runtime, database, principal, guard, fingerprint_key)

    @api.post("/v1/demo/load", operation_id="loadDemo")
    def load_demo(caller: Caller) -> views.DemoLoadResult:
        """All or nothing, through the same path as any submission. Repeating it stores nothing new."""
        with own(caller, write=True) as ws:
            guard.require_writable(ws.db)
            key = fingerprint_key()
            stored = 0
            decisions: list[views.DecisionView] = []
            for submission in demo.submissions():
                try:
                    done = service.submit(ws, submission, key)
                except ApiError as refused:
                    if refused.code != "SUBMISSION_FORGOTTEN":  # forgotten demonstration data stays forgotten
                        raise
                    continue
                stored += not done.replayed and done.result.session_id is not None
                decisions += done.result.decisions
            if stored:
                store.audit(ws, "DEMO_LOAD")
        return views.DemoLoadResult(sessions_submitted=stored, decisions=decisions)
