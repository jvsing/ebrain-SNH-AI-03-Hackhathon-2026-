"""The one-time listener that receives the sign-in code on this computer.

The authentication server returns the browser to exactly http://127.0.0.1:53682/callback, so the one-time
state cannot ride in that address. As on the web (D-53) it binds the flow to one browser instead: the
browser first opens a single-use local start address, receives the state in a cookie, and only a callback
carrying that cookie is accepted, once.
"""

import hmac
import re
import secrets
import socketserver
import sys
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import TracebackType
from typing import Any, Self
from urllib.parse import parse_qs, urlsplit

from .errors import CliError

HOST = "127.0.0.1"
PORT = 53682
CALLBACK_PATH = "/callback"
COOKIE = "ebrain-cli-flow"
TIMEOUT = 300.0  # seconds to finish in the browser; the same as the web flow
_CODE = re.compile(r"[A-Za-z0-9._~-]{1,512}")
_REASON = re.compile(r"[a-z0-9_]{1,40}")


class _Server(ThreadingHTTPServer):
    # On Windows the option would let a second listener take over the port.
    allow_reuse_address = sys.platform != "win32"
    daemon_threads = True
    owner: "Loopback"

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)  # without the name lookup of HTTPServer
        self.server_name, self.server_port = HOST, self.server_address[1]

    def handle_error(self, request: Any, client_address: Any) -> None:
        pass  # never print anything about a request


class _Handler(BaseHTTPRequestHandler):
    server: _Server
    timeout = 10
    server_version = "ebrain-cli"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:
        pass  # request lines carry one-time codes

    def do_GET(self) -> None:  # noqa: N802 - name required by the base class
        owner = self.server.owner
        status, headers, text = owner.respond(self.path, self.headers.get("Host", ""), self.headers.get("Cookie", ""))
        body = text.encode()
        try:
            self.send_response(status)
            for name, value in {
                **headers,
                "Content-Type": "text/plain; charset=utf-8",
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
            }.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)
        finally:
            owner.answered()


class Loopback:
    def __init__(self, authorize: Callable[[str], str], port: int = PORT) -> None:
        self._ticket = secrets.token_urlsafe(24)
        self._state = secrets.token_urlsafe(32)
        self._lock = threading.Lock()
        self._started = False
        self._consumed = False
        self._code: str | None = None
        self._reason = ""
        self._done = threading.Event()
        try:
            self._server = _Server((HOST, port), _Handler)
        except OSError:
            raise CliError(
                f"Port {port} on {HOST} is in use. Close the other sign-in that is waiting, then try again."
            ) from None
        self._server.owner = self
        self.port = self._server.server_port
        self.redirect_uri = f"http://{HOST}:{self.port}{CALLBACK_PATH}"
        self._target = authorize(self.redirect_uri)
        self.start_url = f"http://{HOST}:{self.port}/start/{self._ticket}"
        self._thread = threading.Thread(target=self._server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)

    @property
    def address(self) -> tuple[str, int]:
        bound = self._server.socket.getsockname()
        return str(bound[0]), int(bound[1])

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(
        self, kind: type[BaseException] | None, value: BaseException | None, trace: TracebackType | None
    ) -> None:
        self._server.shutdown()
        self._server.server_close()

    def respond(self, target: str, host: str, cookies: str) -> tuple[int, dict[str, str], str]:
        no_headers: dict[str, str] = {}
        refused = (400, no_headers, "Refused. This address is not valid or was already used. Return to the terminal.\n")
        if host != f"{HOST}:{self.port}":  # a name that merely resolves here is not accepted
            return refused
        url = urlsplit(target)
        if url.path.startswith("/start/"):
            with self._lock:
                good = hmac.compare_digest(url.path.encode(), f"/start/{self._ticket}".encode())
                if not good or self._started:
                    return refused
                self._started = True
            cookie = f"{COOKIE}={self._state}; Path={CALLBACK_PATH}; Max-Age={int(TIMEOUT)}; HttpOnly; SameSite=Lax"
            return 303, {"Location": self._target, "Set-Cookie": cookie}, "Continuing to sign-in.\n"
        if url.path != CALLBACK_PATH:
            return 404, {}, "Not found.\n"
        presented = next(
            (value for name, _, value in (c.strip().partition("=") for c in cookies.split(";")) if name == COOKIE),
            "",
        )
        with self._lock:
            # A request without the state neither completes nor spoils the flow.
            if self._consumed or not hmac.compare_digest(presented.encode(), self._state.encode()):
                return refused
            self._consumed = True
            query = parse_qs(url.query)
            code = query.get("code", [""])[0]
            if _CODE.fullmatch(code) and "error" not in query:
                self._code = code
            else:
                reason = query.get("error_code", query.get("error", [""]))[0]
                self._reason = reason if _REASON.fullmatch(reason) else ""
        expired = {"Set-Cookie": f"{COOKIE}=; Path={CALLBACK_PATH}; Max-Age=0; HttpOnly; SameSite=Lax"}
        return 200, expired, "The sign-in answer arrived. Close this tab and return to the terminal for the result.\n"

    def answered(self) -> None:
        if self._consumed:
            self._done.set()  # only after the browser has its page

    def wait(self, timeout: float = TIMEOUT) -> str:
        deadline = time.monotonic() + timeout
        while not self._done.wait(0.2):  # short waits keep Ctrl+C working on Windows
            if time.monotonic() >= deadline:
                raise CliError(
                    "Sign-in timed out and nothing was stored. If the browser ended on the E-BRAIN website instead "
                    f"of a local page, {self.redirect_uri} is missing from the project's allowed redirect URLs."
                )
        if self._code is None:
            reason = f" ({self._reason})" if self._reason else ""
            raise CliError(f"Sign-in was not completed{reason}. Nothing was stored.")
        return self._code
