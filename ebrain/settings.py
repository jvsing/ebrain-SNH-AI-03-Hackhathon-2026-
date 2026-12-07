"""Runtime configuration from the environment. Privileged credentials are refused at startup."""

import base64
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlparse
from uuid import UUID

LOCAL_HOSTS = {"127.0.0.1", "localhost", "host.docker.internal"}
MIN_FINGERPRINT_KEY = 32  # characters; Render generates a 256-bit value
# Website cards that stay hidden until the operator has tested the tool. "cursor-link" is its one-click link.
VERIFIABLE_TOOLS = frozenset({"claude", "chatgpt", "cursor", "cursor-link", "hermes", "codex", "claude-code"})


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
    remote_mcp: bool = False
    # Who may use remote MCP: Supabase user ids, or only "*" for every account. Empty admits nobody.
    remote_allow: frozenset[str] = frozenset()
    db_limit_bytes: int = 500_000_000
    guard_pause_pct: int = 80
    guard_warn_pct: int = 90
    guard_full_pct: int = 95
    verified_tools: tuple[str, ...] = ()
    import_enabled: bool = False
    budget_memories: int = 1000
    budget_evidence_bytes: int = 5_000_000
    staging_bytes: int = 20_000_000
    imports_per_day: int = 3
    import_concurrency: int = 2

    def remote_allows(self, user_id: UUID) -> bool:
        return self.remote_allow == {"*"} or str(user_id) in self.remote_allow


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
    remote_mcp = get("EBRAIN_REMOTE_MCP") == "on"
    if remote_mcp:
        origin = urlparse(app_url)
        if (
            not origin.hostname
            or origin.username is not None
            or origin.path
            or origin.params
            or origin.query
            or origin.fragment
        ):
            raise ConfigurationError("APP_URL must be a plain origin when remote MCP is enabled")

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

    try:
        db_limit = int(get("EBRAIN_DB_LIMIT_BYTES") or "500000000")
        pause = int(get("EBRAIN_GUARD_PAUSE_PCT") or "80")
        warn = int(get("EBRAIN_GUARD_WARN_PCT") or "90")
        full = int(get("EBRAIN_GUARD_FULL_PCT") or "95")
    except ValueError:
        raise ConfigurationError("Storage guard values must be integers") from None
    if db_limit <= 0 or not 0 < pause <= warn <= full <= 100:
        raise ConfigurationError("Storage guard thresholds are out of order or the database limit is invalid")

    verified = tuple(t for t in (part.strip().lower() for part in get("EBRAIN_VERIFIED_TOOLS").split(",")) if t)
    unknown = set(verified) - VERIFIABLE_TOOLS
    if unknown:
        raise ConfigurationError(f"EBRAIN_VERIFIED_TOOLS accepts only: {', '.join(sorted(VERIFIABLE_TOOLS))}")

    limits: dict[str, int] = {}
    for field_name, variable, default in (
        ("budget_memories", "EBRAIN_BUDGET_MEMORIES", 1000),
        ("budget_evidence_bytes", "EBRAIN_BUDGET_EVIDENCE_BYTES", 5_000_000),
        ("staging_bytes", "EBRAIN_STAGING_BYTES", 20_000_000),
        ("imports_per_day", "EBRAIN_IMPORTS_PER_DAY", 3),
        ("import_concurrency", "EBRAIN_IMPORT_CONCURRENCY", 2),
    ):
        try:
            limits[field_name] = int(get(variable) or default)
        except ValueError:
            raise ConfigurationError(f"{variable} must be an integer") from None
        if limits[field_name] <= 0:
            raise ConfigurationError(f"{variable} must be positive")

    return Settings(
        import_enabled=get("EBRAIN_IMPORT") == "on",
        **limits,
        verified_tools=verified,
        app_url=app_url,
        port=port,
        local=local,
        auth=auth,
        database=database,
        fingerprint_key=fingerprint_key,
        remote_mcp=remote_mcp,
        remote_allow=frozenset(x.strip().lower() for x in get("EBRAIN_REMOTE_ALLOW").split(",") if x.strip()),
        db_limit_bytes=db_limit,
        guard_pause_pct=pause,
        guard_warn_pct=warn,
        guard_full_pct=full,
    )
