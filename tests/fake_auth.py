"""A stand-in auth server for unit tests: real ES256 signatures, scripted /user answers. Not evidence about
the hosted service."""

import time
import uuid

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
    def __init__(self):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.user_id = str(uuid.uuid4())
        self.identities = [github_identity()]
        self.user_status = 200
        self.user_extra = {}
        self.fail_with = None
        self.requests = []
        self.verifiers = []
        self.client = SupabaseAuth(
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
        return jwt.encode(claims, self.key, algorithm="ES256")

    def handle(self, request):
        self.requests.append((request.method, request.url.path))
        if self.fail_with == "network":
            raise httpx.ConnectError("unreachable", request=request)
        if self.fail_with:
            return httpx.Response(self.fail_with)
        if request.url.path.endswith("/user"):
            if self.user_status != 200:
                return httpx.Response(self.user_status, json={})
            return httpx.Response(200, json={"id": self.user_id, "identities": self.identities, **self.user_extra})
        if request.url.path.endswith("/token"):
            import json

            self.verifiers.append(json.loads(request.content)["code_verifier"])
            return httpx.Response(200, json={"access_token": self.token()})
        return httpx.Response(204)
