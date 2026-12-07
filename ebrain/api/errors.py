"""Problem responses (application/problem+json) and the guard around every request.

Nothing here logs a request. An unexpected failure is answered with a fixed text, and only its type is logged:
tracebacks and driver messages can carry content.
"""

import logging
import secrets

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ebrain.contracts import views

log = logging.getLogger(__name__)

MAX_BODY = 16 * 1024
# 20 evidence items and 50 candidates at their contract limits, with room for JSON escaping.
MAX_SUBMISSION_BODY = 3 * 1024 * 1024


class ApiError(Exception):
    def __init__(self, status: int, code: str, title: str, *, discard_cookie: bool = False) -> None:
        super().__init__(code)
        self.status, self.code, self.title = status, code, title
        self.discard_cookie = discard_cookie


def problem(status: int, code: str, title: str) -> JSONResponse:
    body = views.Problem(
        type=f"/problems/{code.lower().replace('_', '-')}",
        title=title,
        status=status,
        code=code,
        request_id="req_" + secrets.token_hex(8),
    )
    return JSONResponse(
        body.model_dump(),
        status_code=status,
        media_type="application/problem+json",
        headers={"Cache-Control": "no-store"},
    )


def not_found() -> ApiError:
    return ApiError(404, "NOT_FOUND", "No such record.")


class Guard:
    """Limits request bodies, forbids caching and turns any unhandled failure into a safe 500."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope["path"]
        large = (
            path.endswith("/v1/submissions")
            or path == "/mcp"
            or ("/v1/imports/" in path and path.endswith(("/parts", "/extraction", "/preview", "/save")))
        )
        limit = MAX_SUBMISSION_BODY if large else MAX_BODY
        too_large = problem(413, "BODY_TOO_LARGE", "The request is too large.")
        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > limit:
            await too_large(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] != "http.request":
                return  # the client went away
            body += message.get("body", b"")
            if len(body) > limit:
                await too_large(scope, receive, send)
                return
            if not message.get("more_body", False):
                break
        scope.setdefault("state", {})["has_body"] = bool(body)

        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        started = False

        async def forward(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = [(name, value) for name, value in message.get("headers", []) if name != b"cache-control"]
                message["headers"] = [*headers, (b"cache-control", b"no-store")]
            await send(message)

        try:
            await self.app(scope, replay, forward)
        except Exception as error:
            log.error("unhandled failure: %s", type(error).__name__)
            if not started:
                await problem(500, "INTERNAL_ERROR", "Something went wrong. Retry.")(scope, replay, forward)
