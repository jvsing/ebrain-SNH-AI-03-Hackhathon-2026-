"""One ASGI service for web, sign-in routes and API (D-64): `uvicorn ebrain.server:app`."""

import logging
from pathlib import Path

import streamlit as st
from starlette.middleware import Middleware
from starlette.routing import Mount
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ebrain.api.app import create_api
from ebrain.runtime import Runtime, runtime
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


def create_app(rt: Runtime) -> "st.App":
    return st.App(
        Path(__file__).parent / "web" / "streamlit_app.py",
        routes=[*rt.signin.routes(), *installer.routes(rt.settings.app_url), Mount("/api", app=create_api(rt))],
        middleware=[Middleware(SecurityHeaders, https=rt.settings.app_url.startswith("https://"))],
    )


app = create_app(runtime())
