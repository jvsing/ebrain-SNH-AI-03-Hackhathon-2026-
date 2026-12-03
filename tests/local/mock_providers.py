"""LOCAL TESTS ONLY. Mock upstream identity providers, called by the REAL Supabase auth server.

Emulates GitHub (Enterprise-style URL) and a Keycloak realm (stand-in for a second provider).
Nothing here is evidence that real GitHub or Google behave this way.
"""

import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

USERS = {
    "github": {"id": 1001, "login": "riya-dev", "email": "riya@example.test", "verified": True},
    "keycloak": {"id": "kc-1", "login": "riya", "email": "riya@example.test", "verified": True},
}
CODES: dict[str, dict] = {}
TOKENS: dict[str, dict] = {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, body, status=200):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _provider(self):
        return "keycloak" if "openid-connect" in self.path else "github"

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path.endswith(("/login/oauth/authorize", "/openid-connect/auth")):
            code = secrets.token_urlsafe(12)
            CODES[code] = dict(USERS[self._provider()])
            target = query["redirect_uri"][0] + "?" + urlencode({"code": code, "state": query["state"][0]})
            self.send_response(302)
            self.send_header("Location", target)
            self.end_headers()
            return
        user = TOKENS.get(self.headers.get("Authorization", "").split(" ")[-1])
        if user is None:
            return self._json({"message": "bad token"}, 401)
        if url.path.endswith("/user/emails"):
            return self._json([{"email": user["email"], "primary": True, "verified": user["verified"]}])
        if url.path.endswith("/user"):
            return self._json(
                {
                    "id": user["id"],
                    "login": user["login"],
                    "name": user["login"],
                    "email": user["email"],
                    "avatar_url": "",
                }
            )
        if url.path.endswith("/openid-connect/userinfo"):
            return self._json(
                {
                    "sub": user["id"],
                    "preferred_username": user["login"],
                    "name": user["login"],
                    "email": user["email"],
                    "email_verified": user["verified"],
                }
            )
        return self._json({"message": "not found"}, 404)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        if self.path.startswith("/_set/"):
            USERS[self.path.split("/")[-1]] = json.loads(raw)
            return self._json({"ok": True})
        form = {k: v[0] for k, v in parse_qs(raw).items()}
        if not form and raw:
            form = json.loads(raw)
        user = CODES.pop(form.get("code", ""), None)
        if user is None:
            return self._json({"error": "bad_verification_code"}, 400)
        token = secrets.token_urlsafe(16)
        TOKENS[token] = user
        return self._json({"access_token": token, "token_type": "bearer", "scope": "user:email"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9100), Handler).serve_forever()
