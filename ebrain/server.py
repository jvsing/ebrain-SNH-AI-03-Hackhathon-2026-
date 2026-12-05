"""One ASGI service for web, sign-in routes and API (D-64): `uvicorn ebrain.server:app`."""

import logging
import os
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.routing import BaseRoute, Mount
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ebrain.api.app import create_api
from ebrain.auth.web_session import WebSessions
from ebrain.runtime import Runtime, runtime
from ebrain.spa import SPA, ui_mode
from ebrain.web import installer


class _NoAccessLog(logging.Filter):
    """Request lines carry one-time sign-in codes. Streamlit re-enables access logging even under uvicorn's
    --no-access-log, so the lines are dropped at the logger itself."""

    def filter(self, record: logging.LogRecord) -> bool:
        return False


for _name in ("uvicorn.access",):
    logging.getLogger(_name).addFilter(_NoAccessLog())

SECURITY_HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"SAMEORIGIN"),
    (b"referrer-policy", b"same-origin"),
]
HSTS = (b"strict-transport-security", b"max-age=31536000")


class SecurityHeaders:
    def __init__(self, app: ASGIApp, https: bool) -> None:
        self.app = app
        self.headers = [*SECURITY_HEADERS, *([HSTS] if https else [])]

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def add(message: Message) -> None:
            if message["type"] == "http.response.start":
                present = {name.lower() for name, _ in message.get("headers", [])}
                message["headers"] = [*message.get("headers", []), *[h for h in self.headers if h[0] not in present]]
            await send(message)

        await self.app(scope, receive, add)


def create_app(
    rt: Runtime, *, mode: str | None = None, dist: Path | None = None, extra_routes: tuple[BaseRoute, ...] = ()
) -> ASGIApp:
    mode = ui_mode(os.environ if mode is None else {"EBRAIN_UI": mode})
    default_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    spa = SPA(dist or Path(os.environ.get("EBRAIN_UI_DIST", str(default_dist))), mode)
    sessions = WebSessions(rt.auth, rt.settings.app_url, spa.base)
    routes: list[BaseRoute] = [
        *rt.signin.routes(),
        *sessions.routes(),
        *installer.routes(rt.settings.app_url),
        Mount("/api", app=create_api(rt, sessions)),
        *extra_routes,
        *spa.routes(),
    ]
    middleware = [Middleware(SecurityHeaders, https=rt.settings.app_url.startswith("https://"))]
    if mode == "react":
        return Starlette(routes=routes, middleware=middleware)

    import streamlit as st

    return st.App(
        Path(__file__).parent / "web" / "streamlit_app.py",
        routes=routes,
        middleware=middleware,
    )


app = create_app(runtime())
