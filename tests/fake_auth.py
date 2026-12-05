"""A stand-in auth server for unit tests: real ES256 signatures, scripted /user answers. Not evidence about
the hosted service."""

import time
import uuid
from json import loads

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import ec

from ebrain.auth.supabase import SupabaseAuth
from ebrain.settings import AuthSettings

SETTINGS = AuthSettings(
    "https://synthetic.supabase.co", "sb_publishable_synthetic", "https://synthetic.supabase.co/auth/v1"
)


def github_identity(**data):
    return {"provider": "github", "identity_data": {"user_name": "synthetic-dev", "email_verified": True, **data}}


class FakeAuth:
    def __init__(self, auth_type=SupabaseAuth):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.user_id = str(uuid.uuid4())
        self.identities = [github_identity()]
        self.user_status = 200
        self.user_extra = {}
        self.fail_with = None
        self.requests = []
        self.verifiers = []
        self.refreshes = 0
        self.refresh_status = 200
        self.session_lifetime = 600
        self.logout_status = 204
        self.revoke_on_logout = False
        self.refused_tokens = set()
        self.issued_tokens = set()
        self.client = auth_type(
            SETTINGS,
            http=httpx.Client(transport=httpx.MockTransport(self.handle)),
            signing_key=lambda token: self.key.public_key(),
        )

    def token(self, **overrides):
        now = int(time.time())
        claims = {
            "sub": self.user_id,
            "iss": SETTINGS.issuer,
            "aud": "authenticated",
            "exp": now + 600,
            "session_id": "synthetic-session",
            "amr": [{"method": "oauth", "timestamp": now}],
            **overrides,
        }
        claims = {k: v for k, v in claims.items() if v is not None}
        token = jwt.encode(claims, self.key, algorithm="ES256")
        self.issued_tokens.add(token)
        return token

    def handle(self, request):
        self.requests.append((request.method, request.url.path))
        if self.fail_with == "network":
            raise httpx.ConnectError("unreachable", request=request)
        if self.fail_with:
            return httpx.Response(self.fail_with)
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if request.url.path.endswith("/user"):
            if token in self.refused_tokens:
                return httpx.Response(401)
            if self.user_status != 200:
                return httpx.Response(self.user_status, json={})
            return httpx.Response(200, json={"id": self.user_id, "identities": self.identities, **self.user_extra})
        if request.url.path.endswith("/token"):
            grant = request.url.params["grant_type"]
            if grant == "refresh_token":
                self.refreshes += 1
                if self.refresh_status != 200:
                    return httpx.Response(self.refresh_status)
            else:
                self.verifiers.append(loads(request.content)["code_verifier"])
            return httpx.Response(
                200,
                json={
                    "access_token": self.token(jti=str(uuid.uuid4())),
                    "refresh_token": uuid.uuid4().hex,
                    "expires_in": self.session_lifetime,
                },
            )
        if request.url.path.endswith("/logout"):
            self.logout_scope = request.url.params["scope"]
            if self.revoke_on_logout and self.logout_status == 204:
                if self.logout_scope == "global":
                    self.refused_tokens.update(self.issued_tokens)
                else:
                    self.refused_tokens.add(token)
            return httpx.Response(self.logout_status)
        return httpx.Response(204)
