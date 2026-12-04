"""Public addresses for connecting an agent with one command (SCR-026).

`/connect.ps1`, `/connect.sh` and the package itself need no sign-in. They hold client code only: nothing of a
user, of the database or of the environment. The only value put into a script is this service's own address,
taken from its settings and never from a request.
"""

import logging
import re

from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from starlette.routing import Route

from ebrain.web import cli_package

UV_VERSION = "0.11.15"  # the installer of this version is fetched when a computer has no uv
WINDOWS_PATH = "/connect.ps1"
UNIX_PATH = "/connect.sh"
PACKAGE_PATH = f"/download/{cli_package.FILE_NAME}"
_ADDRESS = re.compile(r"https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?")
_NO_STORE = {"cache-control": "no-store"}
log = logging.getLogger(__name__)

WINDOWS_SCRIPT = r"""# E-BRAIN: gives the coding agents on this computer your E-BRAIN memory.
# 1. Gets uv, a Python tool installer, from astral.sh if this computer has none.
# 2. Installs the E-BRAIN command-line tool, with its own Python.
# 3. Runs "ebrain connect": you read the notice, sign in with GitHub in your browser, and Claude Code and
#    Codex are set up. It changes nothing else.
function Connect-Ebrain {
    $ErrorActionPreference = "Stop"
    $server = "@SERVER@"
    $uv = (Get-Command uv -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if (-not $uv) {
        Write-Host "Getting uv @UV@ from astral.sh ..."
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/@UV@/install.ps1 | iex"
        $uv = Join-Path $HOME ".local\bin\uv.exe"
    }
    if (-not (Test-Path $uv)) { throw "uv could not be installed, so E-BRAIN was not installed." }
    Write-Host "Installing E-BRAIN (the first time this also fetches Python; about a minute) ..."
    & $uv tool install --quiet --force --reinstall --python 3.12 "$server@PACKAGE@"
    if ($LASTEXITCODE -ne 0) { throw "E-BRAIN could not be installed. Reinstalling? Close your agents first." }
    $tools = (& $uv tool dir | Out-String).Trim()
    $python = Join-Path $tools "ebrain\Scripts\python.exe"
    & $python -P -m ebrain.cli connect --server $server
}
Connect-Ebrain
"""

UNIX_SCRIPT = r"""#!/bin/sh
# E-BRAIN: gives the coding agents on this computer your E-BRAIN memory.
# 1. Gets uv, a Python tool installer, from astral.sh if this computer has none.
# 2. Installs the E-BRAIN command-line tool, with its own Python.
# 3. Runs "ebrain connect": you read the notice, sign in with GitHub in your browser, and Claude Code and
#    Codex are set up. It changes nothing else.
set -eu
connect_ebrain() {
    server="@SERVER@"
    uv="$(command -v uv || true)"
    if [ -z "$uv" ]; then
        echo "Getting uv @UV@ from astral.sh ..."
        curl -LsSf "https://astral.sh/uv/@UV@/install.sh" | sh
        uv="$HOME/.local/bin/uv"
    fi
    if [ ! -x "$uv" ]; then
        echo "uv could not be installed, so E-BRAIN was not installed." >&2
        return 1
    fi
    echo "Installing E-BRAIN (the first time this also fetches Python; about a minute) ..."
    "$uv" tool install --quiet --force --reinstall --python 3.12 "$server@PACKAGE@"
    python="$("$uv" tool dir)/ebrain/bin/python"
    # Questions are read from the keyboard, not from the pipe this script arrived through.
    if (exec </dev/tty) 2>/dev/null; then
        "$python" -P -m ebrain.cli connect --server "$server" </dev/tty
    else
        "$python" -P -m ebrain.cli connect --server "$server"
    fi
}
connect_ebrain
"""


def script(template: str, server: str) -> str:
    """Raises `ValueError` unless the address is a plain web address: nothing else may enter a script."""
    if not _ADDRESS.fullmatch(server):
        raise ValueError("the service address cannot be written into a script")
    return template.replace("@SERVER@", server).replace("@UV@", UV_VERSION).replace("@PACKAGE@", PACKAGE_PATH)


def _unavailable(error: Exception) -> Response:
    log.error("the installer could not be served: %s", type(error).__name__)
    return PlainTextResponse("The installer is not available on this server.\n", status_code=503, headers=_NO_STORE)


def routes(server: str) -> list[Route]:
    def serve_script(template: str):  # type: ignore[no-untyped-def]
        async def endpoint(request: Request) -> Response:
            try:
                return PlainTextResponse(script(template, server), headers=_NO_STORE)
            except ValueError as error:
                return _unavailable(error)

        return endpoint

    async def package(request: Request) -> Response:
        try:
            data = cli_package.build()
        except OSError as error:
            return _unavailable(error)
        headers = {**_NO_STORE, "content-disposition": f'attachment; filename="{cli_package.FILE_NAME}"'}
        return Response(data, media_type="application/octet-stream", headers=headers)

    return [
        Route(WINDOWS_PATH, serve_script(WINDOWS_SCRIPT)),
        Route(UNIX_PATH, serve_script(UNIX_SCRIPT)),
        Route(PACKAGE_PATH, package),
    ]
