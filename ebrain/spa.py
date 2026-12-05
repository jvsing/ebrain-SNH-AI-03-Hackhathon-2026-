"""Serve the React build without giving it ownership of server routes."""

import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import quote

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response
from starlette.routing import Route

from ebrain.settings import ConfigurationError

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
)
NO_STORE = {"Cache-Control": "no-store"}
PAGE_HEADERS = {**NO_STORE, "Content-Security-Policy": CSP}
RESERVED = {"api", "auth", "ebrain-auth", "download", "ui-assets", "connect.ps1", "connect.sh", "dev", "_stcore"}
ASSET = re.compile(r"[\w.-]+-[A-Za-z0-9_-]{8,}\.[a-zA-Z0-9]+", flags=re.ASCII)


def ui_mode(env: Mapping[str, str]) -> str:
    mode = env.get("EBRAIN_UI", "streamlit")
    if mode not in ("streamlit", "react"):
        raise ConfigurationError("EBRAIN_UI must be streamlit or react")
    return mode


class SPA:
    def __init__(self, dist: Path, mode: str) -> None:
        self.dist = dist.resolve()
        self.base = "/new" if mode == "streamlit" else ""

    async def index(self, request: Request) -> Response:
        path = request.path_params.get("path", "")
        if path.split("/", 1)[0] in RESERVED:
            return PlainTextResponse("Not found.", status_code=404, headers=NO_STORE)
        try:
            html = await run_in_threadpool((self.dist / "index.html").read_text, encoding="utf-8")
        except (OSError, UnicodeError):
            return PlainTextResponse("The new website is not available.", status_code=503, headers=PAGE_HEADERS)
        html = html.replace('<meta name="ebrain-base" content=""', f'<meta name="ebrain-base" content="{self.base}"')
        return HTMLResponse(html, headers=PAGE_HEADERS)

    async def asset(self, request: Request) -> Response:
        filename = request.path_params["path"]
        if ASSET.fullmatch(filename):
            asset = (self.dist / "assets" / filename).resolve()
            if asset.parent == self.dist / "assets" and asset.is_file():
                return FileResponse(asset, headers={"Cache-Control": "public, max-age=31536000, immutable"})
        return PlainTextResponse("Not found.", status_code=404, headers=NO_STORE)

    async def redirect(self, request: Request) -> Response:
        path = quote(request.path_params.get("path", "").lstrip("/"), safe="/")
        query = f"?{request.url.query}" if request.url.query else ""
        return RedirectResponse(f"/{path}{query}", status_code=307, headers=NO_STORE)

    def routes(self) -> list[Route]:
        entry = self.index if self.base else self.redirect
        routes = [
            Route("/ui-assets/assets/{path:path}", self.asset),
            Route("/new", entry),
            Route("/new/{path:path}", entry),
        ]
        if not self.base:
            routes.extend([Route("/", self.index), Route("/{path:path}", self.index)])
        return routes
