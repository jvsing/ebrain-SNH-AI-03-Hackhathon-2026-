"""A minimal remote MCP client for the production security checks, so nothing has to wait for a real tool.

    python scripts/remote_probe.py https://ebrain-uplb.onrender.com

You open the printed address in your own browser and press Allow; this script never signs in. Then type:
call (get_context), refresh, revoke or quit. Tokens stay in memory and are never printed or stored.
"""

import base64
import hashlib
import secrets
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

REDIRECT = "http://127.0.0.1:53690/callback"
MCP_HEADERS = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"}


class Probe:
    def __init__(self, http: httpx.Client, base: str) -> None:
        self.http, self.base = http, base.rstrip("/")
        self.verifier = secrets.token_urlsafe(48)
        self.tokens: dict[str, str] = {}
        self.client_id = ""

    def start(self) -> str:
        """Registers and returns the address to open."""
        body = {
            "client_name": "Release probe",
            "redirect_uris": [REDIRECT],
            "token_endpoint_auth_method": "none",
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
        }
        made = self.http.post(f"{self.base}/register", json=body)
        made.raise_for_status()
        self.client_id = made.json()["client_id"]
        challenge = base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).rstrip(b"=")
        query = {
            "client_id": self.client_id,
            "redirect_uri": REDIRECT,
            "response_type": "code",
            "code_challenge": challenge.decode(),
            "code_challenge_method": "S256",
            "scope": "ebrain",
            "resource": f"{self.base}/mcp",
            "state": secrets.token_urlsafe(16),
        }
        return f"{self.base}/authorize?{urlencode(query)}"

    def _token(self, data: dict[str, str]) -> int:
        answer = self.http.post(f"{self.base}/token", data=data | {"client_id": self.client_id})
        if answer.status_code == 200:
            self.tokens = answer.json()
        return answer.status_code

    def finish(self, code: str) -> int:
        return self._token(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT,
                "code_verifier": self.verifier,
                "resource": f"{self.base}/mcp",
            }
        )

    def refresh(self) -> int:
        return self._token({"grant_type": "refresh_token", "refresh_token": self.tokens.get("refresh_token", "")})

    def call(self) -> tuple[int, str]:
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "get_context", "arguments": {}}}
        headers = MCP_HEADERS | {"Authorization": f"Bearer {self.tokens.get('access_token', '')}"}
        answer = self.http.post(f"{self.base}/mcp", json=body, headers=headers)
        text = answer.json()["result"]["content"][0]["text"] if answer.status_code == 200 else ""
        return answer.status_code, text

    def revoke(self) -> int:
        data = {"token": self.tokens.get("refresh_token", ""), "client_id": self.client_id}
        return self.http.post(f"{self.base}/revoke", data=data).status_code


def wait_for_code() -> str:
    found: list[str] = []

    class Callback(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            query = parse_qs(urlsplit(self.path).query)
            found.extend(query.get("code", query.get("error", [])))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Done. Return to PowerShell.")

        def log_message(self, *args: object) -> None:
            pass  # the address holds a one-time code

    with HTTPServer(("127.0.0.1", 53690), Callback) as server:
        while not found:
            server.handle_request()
    return found[0]


def main() -> None:
    with httpx.Client(timeout=120) as http:
        probe = Probe(http, sys.argv[1])
        url = probe.start()
        print("Open this address in the browser window of the account under test, then press Allow:\n\n" + url + "\n")
        if "--open" in sys.argv:
            webbrowser.open(url)
        print(f"token exchange: HTTP {probe.finish(wait_for_code())}")
        while (word := input("call / refresh / revoke / quit > ").strip()) != "quit":
            if word == "call":
                status, text = probe.call()
                print(f"HTTP {status}", text[:600])
            elif word == "refresh":
                print(f"HTTP {probe.refresh()}")
            elif word == "revoke":
                print(f"HTTP {probe.revoke()}")


if __name__ == "__main__":
    main()
