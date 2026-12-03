"""The API, mounted under /api. S00 implements health, readiness and GET /v1/me of the contract."""

import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ebrain import __version__
from ebrain.auth.supabase import AuthUnavailable, NotEligible, Principal, Unauthenticated
from ebrain.contracts import views
from ebrain.db import health
from ebrain.runtime import Runtime

bearer = HTTPBearer(auto_error=False)


class ApiError(Exception):
    def __init__(self, status: int, code: str, title: str) -> None:
        super().__init__(code)
        self.status, self.code, self.title = status, code, title


def problem(status: int, code: str, title: str) -> JSONResponse:
    body = views.Problem(
        type=f"/problems/{code.lower().replace('_', '-')}",
        title=title,
        status=status,
        code=code,
        request_id="req_" + secrets.token_hex(8),
    )
    return JSONResponse(body.model_dump(), status_code=status, media_type="application/problem+json")


def create_api(runtime: Runtime) -> FastAPI:
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @api.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError) -> JSONResponse:
        return problem(exc.status, exc.code, exc.title)

    @api.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        return problem(500, "INTERNAL_ERROR", "Something went wrong. Retry.")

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

    @api.get("/health")
    def get_health() -> views.Health:
        return views.Health(status="ok", version=__version__)

    @api.get("/ready")
    def get_ready() -> JSONResponse:
        database, baseline = health.check(runtime.settings.database)
        body = views.Readiness(
            sign_in="ok" if runtime.auth else "not_configured", database=database, schema_baseline=baseline
        )
        ready = runtime.auth is not None and database == "ok"
        return JSONResponse(body.model_dump(), status_code=200 if ready else 503)

    @api.get("/v1/me")
    def get_me(caller: Annotated[Principal, Depends(principal)]) -> views.Me:
        # S01 adds the notice acknowledgment and the Personal workspace; until then nothing is provisioned.
        return views.Me(
            user_id=caller.user_id, github_login=caller.github_login, notice_acknowledged=False, workspace_id=None
        )

    return api
