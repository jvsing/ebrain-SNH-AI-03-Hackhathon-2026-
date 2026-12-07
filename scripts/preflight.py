"""Read-only checks of the hosted project and, if given, the deployed service. Prints no secrets.

python scripts/preflight.py                      local secrets file: auth provider and database
python scripts/preflight.py --no-database        auth provider only
python scripts/preflight.py --url https://...    also the deployed service
"""

import argparse
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import envfile  # noqa: E402

from ebrain.db import health  # noqa: E402
from ebrain.settings import ConfigurationError, load  # noqa: E402

failed = False


def check(name: str, passed: object, detail: str = "") -> None:
    global failed
    failed |= not passed
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f"  -> {detail}" if detail else ""))


def auth_provider(url: str, key: str) -> None:
    response = httpx.get(f"{url}/auth/v1/settings", headers={"apikey": key}, timeout=20)
    check("auth settings readable with the publishable key", response.status_code == 200, str(response.status_code))
    if response.status_code != 200:
        return
    settings = response.json()
    enabled = sorted(name for name, on in settings.get("external", {}).items() if on)
    check("GitHub is the only sign-in method", enabled == ["github"], f"enabled: {enabled}")
    check("confirm e-mail on (no auto-confirm)", settings.get("mailer_autoconfirm") is False)
    print(f"[NOTE] new sign-ups disabled: {settings.get('disable_signup')} (must be False for the pilot)")
    keys = httpx.get(f"{url}/auth/v1/.well-known/jwks.json", timeout=20).json().get("keys", [])
    algorithms = sorted({str(k.get("alg")) for k in keys})
    check("asymmetric signing key published", set(algorithms) & {"ES256", "RS256"}, str(algorithms))


def deployment(url: str, expect_baseline: str, remote_mcp: bool) -> None:
    base = url.rstrip("/")
    health_response = httpx.get(f"{base}/api/health", timeout=120)
    check("deployed API answers", health_response.status_code == 200, str(health_response.status_code))
    page = httpx.get(base + "/", timeout=60)
    check("web page served over HTTPS", base.startswith("https://") and page.status_code == 200)
    ready = httpx.get(f"{base}/api/ready", timeout=60)
    check("deployed sign-in and database ready", ready.status_code == 200, ready.text[:200])
    check(
        "deployed database schema",
        ready.status_code == 200 and ready.json().get("schema_baseline") == expect_baseline,
        expect_baseline,
    )
    check("API refuses anonymous calls", httpx.get(f"{base}/api/v1/me", timeout=60).status_code == 401)
    start = httpx.get(f"{base}/ebrain-auth/start", timeout=60, follow_redirects=False)
    cookie = start.headers.get("set-cookie", "")
    check(
        "sign-in starts with a bound, protected cookie",
        cookie.startswith("__Host-") and all(x in cookie.lower() for x in ("httponly", "secure")),
    )
    if remote_mcp:
        resource = httpx.get(f"{base}/.well-known/oauth-protected-resource/mcp", timeout=60)
        found = resource.status_code == 200 and resource.json().get("resource") == f"{base}/mcp"
        check("MCP discovery advertises its resource", found, str(resource.status_code))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-database", action="store_true")
    parser.add_argument("--url")
    parser.add_argument("--expect-baseline", default=health.SCHEMA_BASELINE)
    parser.add_argument("--remote-mcp", action="store_true", help="also check public MCP resource discovery")
    options = parser.parse_args()
    values = envfile.load()
    if options.no_database:
        values.pop("DATABASE_PASSWORD", None)
    try:
        settings = load({k: v for k, v in values.items() if k != "APP_URL"})
    except ConfigurationError as exc:
        check("configuration is safe", False, str(exc))
        return 1
    try:
        if settings.auth is None:
            check("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY are set", False)
        else:
            auth_provider(settings.auth.supabase_url, settings.auth.publishable_key)
        if options.no_database:
            print("[SKIP] database")
        else:
            state, baseline = health.check(settings.database, timeout=20)
            check(
                "restricted database login and schema",
                state == "ok" and baseline == options.expect_baseline,
                f"{state}, baseline {baseline}",
            )
        if options.url:
            deployment(options.url, options.expect_baseline, options.remote_mcp)
    except httpx.HTTPError as exc:
        check("request completed", False, type(exc).__name__)  # class only: messages can echo configuration
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
