"""The API, mounted under /api: the operations of the deadline MVP contract (ebrain.contracts.api).

Every private operation acts only on the workspace of the verified principal. No operation accepts an owner
or workspace identifier.
"""

from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.exceptions import HTTPException
from starlette.responses import Response

from ebrain import __version__
from ebrain.auth.supabase import AuthUnavailable, NotEligible, Principal, Unauthenticated
from ebrain.contracts import views
from ebrain.db import health
from ebrain.db.access import Database, DatabaseUnavailable, NoticeRequired
from ebrain.runtime import Runtime

from . import notice
from .errors import ApiError, Guard, problem

bearer = HTTPBearer(auto_error=False)


def _handlers(api: FastAPI) -> None:
    @api.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError) -> JSONResponse:
        return problem(exc.status, exc.code, exc.title)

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


def create_api(runtime: Runtime) -> FastAPI:
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.add_middleware(Guard)
    _handlers(api)
    database = Database(runtime.settings.database)

    def principal(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> Principal:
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
        return views.Health(status="ok", version=__version__)

    @api.get("/ready", operation_id="getReadiness", response_model=views.Readiness)
    def get_ready() -> JSONResponse:
        state, baseline = health.check(runtime.settings.database)
        body = views.Readiness(
            sign_in="ok" if runtime.auth else "not_configured", database=state, schema_baseline=baseline
        )
        ready = runtime.auth is not None and state == "ok"
        return JSONResponse(body.model_dump(), status_code=200 if ready else 503)

    @api.get("/v1/notice", operation_id="getNotice")
    def get_notice() -> views.NoticeView:
        return notice.current()

    @api.get("/v1/me", operation_id="getMe")
    def get_me(caller: Caller) -> views.Me:
        return me(caller)

    @api.post("/v1/me/notice", operation_id="acknowledgeNotice")
    def acknowledge_notice(caller: Caller, body: views.AcknowledgeNotice) -> views.Me:
        if body.version != notice.NOTICE_VERSION:
            raise ApiError(409, "NOTICE_ACKNOWLEDGMENT_REQUIRED", "The notice changed. Read the current version.")
        database.acknowledge(caller, notice.NOTICE_VERSION)
        return me(caller)

    return api
