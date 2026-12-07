"""The HTTP contract of the deadline MVP, as signatures only.

`scripts/export_contract.py` renders it to docs/contracts/openapi-mvp.yaml, the reviewed artifact; CI
fails if the two differ. This module is never mounted in the running service: slices implement the
operations. Every operation except health, readiness, notice and client configuration needs a live,
eligible web or agent session (D-54, D-59, D-62), and acts only on the caller's own Personal workspace
(D-60).
"""

from datetime import datetime
from typing import Annotated, Any, Literal, NoReturn
from uuid import UUID

from fastapi import APIRouter, FastAPI, Query, Security
from fastapi.security import APIKeyCookie, APIKeyHeader, HTTPBearer

from . import views as v
from .graph import GraphPayload
from .submission import Submission
from .vocabulary import ClaimStatus

CONTRACT_VERSION = "0.2.0"

user_session = HTTPBearer(
    scheme_name="userSession",
    description=(
        "Supabase access token of a GitHub sign-in (web) or of the CLI's own session. The signature, issuer, "
        "audience and expiry are verified AND the auth server confirms the session on every call. The account "
        "must hold exactly one verified GitHub identity. If this cannot be confirmed the call is refused."
    ),
)
web_session = APIKeyCookie(name="__Host-ebsid", scheme_name="webSession", description="Opaque browser session.")
csrf = APIKeyHeader(name="X-CSRF-Token", scheme_name="webCsrf", description="Required for cookie-authenticated writes.")


def _errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    return {code: {"model": v.Problem} for code in codes}


PUBLIC = _errors(429, 500)
SIGNED_IN = _errors(401, 403, 429, 500, 503)
ONBOARDED = _errors(401, 403, 409, 422, 429, 500, 503)  # 409 NOTICE_ACKNOWLEDGMENT_REQUIRED


def _stub() -> NoReturn:
    raise NotImplementedError("contract signature only")


public = APIRouter(prefix="/api")
private = APIRouter(prefix="/api/v1", dependencies=[Security(user_session), Security(web_session)])
browser = APIRouter(prefix="/api/v1/session", dependencies=[Security(web_session)])


@public.get("/health", operation_id="getHealth", response_model=v.Health, tags=["system"])
def get_health() -> v.Health:
    _stub()


@public.get(
    "/ready",
    operation_id="getReadiness",
    response_model=v.Readiness,
    responses={503: {"model": v.Readiness}},
    tags=["system"],
)
def get_readiness() -> v.Readiness:
    """503 until sign-in and the restricted database login both work. Reports states only, never details."""
    _stub()


@public.get("/v1/notice", operation_id="getNotice", response_model=v.NoticeView, responses=PUBLIC, tags=["system"])
def get_notice() -> v.NoticeView:
    _stub()


@public.get(
    "/v1/client-config",
    operation_id="getClientConfig",
    response_model=v.ClientConfig,
    responses=PUBLIC | _errors(503),
    tags=["system"],
)
def get_client_config(include_features: bool = False) -> v.ClientConfig:
    """Public values the command-line tool needs to start its own sign-in (D-62). Never a secret."""
    _stub()


@private.get("/me", operation_id="getMe", response_model=v.Me, responses=SIGNED_IN, tags=["identity"])
def get_me() -> v.Me:
    _stub()


@browser.get("", operation_id="getWebSession", responses=SIGNED_IN, tags=["identity"])
def get_web_session() -> v.SessionView:
    _stub()


@browser.post(
    "/logout", operation_id="logoutWebSession", responses=SIGNED_IN, tags=["identity"], dependencies=[Security(csrf)]
)
def logout_web_session() -> v.LogoutResult:
    _stub()


@browser.post(
    "/logout-all",
    operation_id="logoutAllSessions",
    responses=SIGNED_IN,
    tags=["identity"],
    dependencies=[Security(csrf)],
)
def logout_all_sessions() -> v.LogoutResult:
    _stub()


@private.get("/setup", operation_id="getSetup", responses=SIGNED_IN, tags=["sources"])
def get_setup() -> v.SetupInfo:
    _stub()


@private.get("/agents/status", operation_id="getAgentStatus", responses=ONBOARDED, tags=["sources"])
def get_agent_status() -> v.AgentStatusList:
    _stub()


@private.get("/connections", operation_id="listConnections", responses=ONBOARDED | _errors(404), tags=["sources"])
def list_connections() -> v.ConnectionList:
    """Lists the current user's remote tool connections when remote MCP is enabled."""
    _stub()


@private.delete(
    "/connections/{grant_id}",
    operation_id="disconnectConnection",
    status_code=204,
    responses=ONBOARDED | _errors(404),
    tags=["sources"],
    dependencies=[Security(csrf)],
)
def disconnect_connection(grant_id: UUID) -> None:
    """Revokes the current user's connection and its credentials."""
    _stub()


@private.get(
    "/imports",
    operation_id="listImports",
    response_model=v.ImportList,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
)
def list_imports() -> v.ImportList:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports",
    operation_id="createImport",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def create_import(body: v.ImportCreate) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.get(
    "/imports/pending",
    operation_id="getPendingImport",
    response_model=v.ImportPending,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
)
def get_pending_import() -> v.ImportPending:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/next-part",
    operation_id="nextImportPart",
    response_model=v.ImportNextPart,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def next_import_part() -> v.ImportNextPart:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/parts/{part_id}/extraction",
    operation_id="saveImportExtraction",
    response_model=v.ImportExtractionResult,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def save_import_extraction(part_id: UUID, body: v.ImportExtraction) -> v.ImportExtractionResult:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/parts",
    operation_id="addImportParts",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def add_import_parts(import_id: UUID, body: v.ImportParts) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/github",
    operation_id="stageRepository",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def stage_repository(import_id: UUID, body: v.ImportRepository) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/ready",
    operation_id="finishImportStaging",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def finish_import_staging(import_id: UUID) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/preview",
    operation_id="previewImport",
    response_model=v.ImportPreview,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def preview_import(import_id: UUID, body: v.ImportSelection) -> v.ImportPreview:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/save",
    operation_id="saveImport",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def save_import(import_id: UUID, body: v.ImportSelection) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/discard",
    operation_id="discardImport",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def discard_import(import_id: UUID) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/imports/{import_id}/undo",
    operation_id="undoImport",
    response_model=v.ImportJobView,
    responses=ONBOARDED | _errors(404, 429),
    tags=["import"],
    dependencies=[Security(csrf)],
)
def undo_import(import_id: UUID) -> v.ImportJobView:
    """Available when import is switched on."""
    _stub()


@private.post(
    "/me/notice", operation_id="acknowledgeNotice", response_model=v.Me, responses=ONBOARDED, tags=["identity"]
)
def acknowledge_notice(body: v.AcknowledgeNotice) -> v.Me:
    """Stores the acknowledgment and creates the Personal workspace once (FR-002, BR-045)."""
    _stub()


@private.post(
    "/submissions", operation_id="submit", response_model=v.SubmissionResult, responses=ONBOARDED, tags=["memory"]
)
def submit(body: Submission) -> v.SubmissionResult:
    """Validates, screens and resolves candidates synchronously (D-61). Idempotent by idempotency_key."""
    _stub()


@private.get(
    "/memories", operation_id="listMemories", response_model=v.MemoryList, responses=ONBOARDED, tags=["memory"]
)
def list_memories(
    q: Annotated[str | None, Query(max_length=200)] = None,
    project: str | None = None,
    status: ClaimStatus | None = None,
    valid_at: datetime | None = None,
    known_at: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> v.MemoryList:
    """Current memories, or the view at the given clocks (FR-027). Historical views are read-only."""
    _stub()


@private.get(
    "/memories/{memory_id}",
    operation_id="getMemory",
    response_model=v.MemoryDetail,
    responses=ONBOARDED | _errors(404),
    tags=["memory"],
)
def get_memory(memory_id: UUID) -> v.MemoryDetail:
    _stub()


@private.post("/ask", operation_id="ask", response_model=v.AskResult, responses=ONBOARDED, tags=["retrieval"])
def ask(body: v.AskRequest) -> v.AskResult:
    """Keyword retrieval; stores an answer-time evidence snapshot (FR-031, FR-032)."""
    _stub()


@private.get(
    "/context", operation_id="getContext", response_model=v.ContextPack, responses=ONBOARDED, tags=["retrieval"]
)
def get_context(project: str | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 50) -> v.ContextPack:
    _stub()


@private.get(
    "/evidence/{snapshot_id}",
    operation_id="getEvidence",
    response_model=v.Snapshot,
    responses=ONBOARDED | _errors(404),
    tags=["retrieval"],
)
def get_evidence(snapshot_id: UUID, agent_labels: bool = False) -> v.Snapshot:
    """A forwarded link opens nothing for anyone else: unknown and foreign both give 404 (BR-043)."""
    _stub()


@private.get(
    "/conflicts", operation_id="listConflicts", response_model=v.ConflictList, responses=ONBOARDED, tags=["memory"]
)
def list_conflicts(project: str | None = None) -> v.ConflictList:
    """E-BRAIN never picks a winner by itself (BR-009); the owner can, with resolveConflict."""
    _stub()


@private.post(
    "/conflicts/resolve",
    operation_id="resolveConflict",
    response_model=v.ResolveResult,
    responses=ONBOARDED | _errors(404),
    tags=["memory"],
)
def resolve_conflict(body: v.ResolveRequest) -> v.ResolveResult:
    """Records the owner's decision as evidence. Website sessions only: an agent is refused."""
    _stub()


@private.get(
    "/sessions", operation_id="listSessions", response_model=v.SessionList, responses=ONBOARDED, tags=["sources"]
)
def list_sessions(project: str | None = None, limit: Annotated[int, Query(ge=1, le=200)] = 100) -> v.SessionList:
    _stub()


@private.get(
    "/sessions/{session_id}",
    operation_id="getSession",
    response_model=v.SessionDetail,
    responses=ONBOARDED | _errors(404),
    tags=["sources"],
)
def get_session(session_id: UUID) -> v.SessionDetail:
    _stub()


@private.post(
    "/forget/preview",
    operation_id="previewForget",
    response_model=v.ForgetPreview,
    responses=ONBOARDED | _errors(404),
    tags=["forget"],
)
def preview_forget(body: v.ForgetRequest) -> v.ForgetPreview:
    _stub()


@private.post(
    "/forget/confirm",
    operation_id="confirmForget",
    response_model=v.ForgetReceipt,
    responses=ONBOARDED | _errors(404),
    tags=["forget"],
)
def confirm_forget(body: v.ForgetConfirm) -> v.ForgetReceipt:
    """Irreversible. Blocks and purges in one transaction; a stale revision is 409 REVISION_CONFLICT (BR-020)."""
    _stub()


@private.get("/graph", operation_id="getGraph", response_model=GraphPayload, responses=ONBOARDED, tags=["mesh"])
def get_graph(
    project: str | None = None,
    include_evidence: bool = False,
    limit: Annotated[int, Query(ge=1, le=1000)] = 400,
    grouping: Literal["project", "source"] = "project",
    pin: Annotated[list[UUID], Query(max_length=10)] = [],  # noqa: B006
) -> GraphPayload:
    _stub()


@private.post(
    "/demo/load", operation_id="loadDemo", response_model=v.DemoLoadResult, responses=ONBOARDED, tags=["demo"]
)
def load_demo() -> v.DemoLoadResult:
    """Submits the labelled synthetic dataset through the real pipeline into the caller's own workspace."""
    _stub()


def contract_app() -> FastAPI:
    app = FastAPI(
        title="E-BRAIN deadline MVP API",
        version=CONTRACT_VERSION,
        description="Contract-first source of truth for SCR-024. The full-product contract stays in openapi.yaml.",
    )
    app.include_router(public)
    app.include_router(private)
    app.include_router(browser)
    document = app.openapi()
    for methods in document["paths"].values():
        for method, operation in methods.items():
            if method in ("get", "head"):
                continue
            requirements = operation.get("security", [])
            operation["security"] = [
                {**entry, "webCsrf": []} if "webSession" in entry else entry
                for entry in requirements
                if "webCsrf" not in entry
            ]
    return app
