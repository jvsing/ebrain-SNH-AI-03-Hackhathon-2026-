"""Runtime configuration from the environment. Privileged credentials are refused at startup."""

import base64
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlparse

LOCAL_HOSTS = {"127.0.0.1", "localhost", "host.docker.internal"}
MIN_FINGERPRINT_KEY = 32  # characters; Render generates a 256-bit value


class ConfigurationError(Exception):
    """Unsafe configuration. The service must not start with it. Messages never contain values."""


@dataclass(frozen=True)
class AuthSettings:
    supabase_url: str
    publishable_key: str
    issuer: str


@dataclass(frozen=True)
class DatabaseSettings:
    url: str
    password: str


@dataclass(frozen=True)
class Settings:
    app_url: str
    port: int
    local: bool
    auth: AuthSettings | None
    database: DatabaseSettings | None
    # Keys the Forget fingerprints (BR-020). Without it nothing is submitted or forgotten. Never shown.
    fingerprint_key: bytes | None = field(default=None, repr=False)


def _is_privileged_key(key: str) -> bool:
    if key.startswith("sb_secret_"):
        return True
    parts = key.split(".")
    if len(parts) != 3:
        return False
    try:
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except ValueError:
        return True
    return bool(payload.get("role") != "anon")


def _require_https(name: str, url: str, local: bool) -> None:
    parsed = urlparse(url)
    if parsed.scheme == "https":
        return
    if local and parsed.scheme == "http" and parsed.hostname in LOCAL_HOSTS:
        return
    raise ConfigurationError(f"{name} must be an https URL")


def load(env: Mapping[str, str]) -> Settings:
    def get(name: str) -> str:
        return env.get(name, "").strip()

    local = get("EBRAIN_ENV") == "local"
    port = int(get("PORT") or "8000")
    hostname = get("RENDER_EXTERNAL_HOSTNAME")
    app_url = (get("APP_URL") or get("RENDER_EXTERNAL_URL") or (f"https://{hostname}" if hostname else "")).rstrip("/")
    if app_url:
        _require_https("APP_URL", app_url, local)
    else:
        app_url = f"http://127.0.0.1:{port}"  # a developer machine; cookies still need a secure context

    auth = None
    supabase_url, key = get("SUPABASE_URL").rstrip("/"), get("SUPABASE_PUBLISHABLE_KEY")
    if supabase_url and key:
        _require_https("SUPABASE_URL", supabase_url, local)
        if _is_privileged_key(key):
            raise ConfigurationError("SUPABASE_PUBLISHABLE_KEY holds a privileged key; use the publishable key")
        issuer = (get("SUPABASE_ISSUER") if local else "") or f"{supabase_url}/auth/v1"
        auth = AuthSettings(supabase_url, key, issuer)

    database = None
    url, password = get("DATABASE_URL"), get("DATABASE_PASSWORD")
    if url and password:
        parsed = urlparse(url)
        user = parsed.username or ""
        if not (user == "ebrain_app" or user.startswith("ebrain_app.")):
            raise ConfigurationError("DATABASE_URL must use the restricted role ebrain_app")
        if parsed.password:
            raise ConfigurationError("DATABASE_URL must not contain the password; use DATABASE_PASSWORD")
        if not local and "sslmode=require" not in parsed.query and "sslmode=verify" not in parsed.query:
            raise ConfigurationError("DATABASE_URL must require TLS (sslmode=require)")
        database = DatabaseSettings(url, password)

    secret = get("EBRAIN_FINGERPRINT_KEY")
    if secret and len(secret) < MIN_FINGERPRINT_KEY:
        raise ConfigurationError("EBRAIN_FINGERPRINT_KEY is too short")
    fingerprint_key = secret.encode() if secret else None

    return Settings(
        app_url=app_url, port=port, local=local, auth=auth, database=database, fingerprint_key=fingerprint_key
    )
