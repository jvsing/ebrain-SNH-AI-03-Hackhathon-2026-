"""S00 end to end, LOCAL: the production container under free-tier limits (512 MB, 0.1 CPU) against the real
Supabase auth server and Postgres, with MOCK upstream providers. Proves nothing about the hosted service.

Needs Docker, the Supabase CLI and `playwright` with Chromium.   python tests/local/e2e.py
"""

import os
import re
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx
import psycopg
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from hosted_setup import build  # noqa: E402

APP = "http://127.0.0.1:8080"
MOCK = "http://127.0.0.1:9100"
IMAGE, NAME = "ebrain:e2e", "ebrain-e2e"
EXCLUDE = "realtime,storage-api,imgproxy,studio,edge-runtime,logflare,vector,supavisor,postgres-meta"
SLOW = 120_000
FAILED: list[str] = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  -> {detail}" if detail else ""), flush=True)
    if not ok:
        FAILED.append(name)


def run(*command, **kwargs):
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", **kwargs)


def supabase(*args):
    result = run("supabase", *args, "--workdir", str(HERE), shell=os.name == "nt")
    if result.returncode:
        raise SystemExit(f"supabase {args[0]} failed: {result.stderr[-800:]}")
    return result.stdout


def mock(provider="github", **user):
    httpx.post(f"{MOCK}/_set/{provider}", json=user).raise_for_status()


RIYA = dict(id=1001, login="riya-dev", email="riya@example.test", verified=True)


def memory():
    return run("docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", NAME).stdout.strip()


def signed_in(page):
    found = page.get_by_text(re.compile(r"Signed in as ")).first
    found.wait_for(timeout=SLOW)
    return found.inner_text().split("Signed in as ")[1].strip()


def sign_in(page):
    page.goto(APP, timeout=SLOW)
    page.locator("#signin").click(timeout=SLOW)


def shows(page, text):
    page.get_by_text(text).first.wait_for(timeout=SLOW)
    return True


def main():
    supabase("stop", "--no-backup")
    supabase("start", "-x", EXCLUDE)
    values = dict(line.split("=", 1) for line in supabase("status", "-o", "env").splitlines() if "=" in line)
    values = {k: v.strip().strip('"') for k, v in values.items()}
    password = secrets.token_hex(16)
    with psycopg.connect(values["DB_URL"], autocommit=True) as db:
        db.execute(build(password))
    check("hosted setup SQL runs as the non-superuser postgres of a real Supabase database", True)

    built = run("docker", "build", "-q", "-t", IMAGE, str(ROOT))
    if built.returncode:
        raise SystemExit(built.stderr[-1500:])
    provider = subprocess.Popen([sys.executable, str(HERE / "mock_providers.py")])
    run("docker", "rm", "-f", NAME)
    env = {
        "EBRAIN_ENV": "local",
        "APP_URL": APP,
        "SUPABASE_URL": "http://host.docker.internal:54321",
        "SUPABASE_ISSUER": "http://127.0.0.1:54321/auth/v1",
        "SUPABASE_PUBLISHABLE_KEY": values["ANON_KEY"],
        "DATABASE_URL": "postgresql://ebrain_app@host.docker.internal:54322/postgres",
        "DATABASE_PASSWORD": password,
    }
    flags = [part for k, v in env.items() for part in ("-e", f"{k}={v}")]
    started = time.time()
    run(
        "docker",
        "run",
        "-d",
        "--name",
        NAME,
        "--memory=512m",
        "--memory-swap=512m",
        "--cpus=0.1",
        "-p",
        "127.0.0.1:8080:10000",
        *flags,
        IMAGE,
    ).check_returncode()
    peak: list[float] = []
    stop = threading.Event()

    def watch():
        while not stop.is_set():
            found = re.match(r"([\d.]+)MiB", memory())
            if found:
                peak.append(float(found.group(1)))
            stop.wait(1)

    watcher = threading.Thread(target=watch)
    try:
        while time.time() - started < 300:
            try:
                if httpx.get(APP + "/api/health", timeout=3).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(1)
        check(
            "cold start under free-tier limits", time.time() - started < 120, f"{time.time() - started:.0f}s to healthy"
        )
        watcher.start()
        ready = httpx.get(APP + "/api/ready", timeout=60)
        check("restricted role reaches the database", ready.status_code == 200, ready.text)
        mock(**RIYA)
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--host-resolver-rules=MAP host.docker.internal 127.0.0.1"])
            try:
                browser_checks(browser, values)
            finally:
                browser.close()
    finally:
        stop.set()
        if watcher.is_alive():
            watcher.join()
        state = run("docker", "inspect", "-f", "{{.State.OOMKilled}} {{.State.Running}}", NAME).stdout.strip()
        log = run("docker", "logs", NAME)
        written = log.stdout + log.stderr
        check("no out-of-memory kill; still running", state == "false true", state)
        check(
            "peak memory fits the 512 MB free instance",
            bool(peak) and max(peak) < 450,
            f"peak {max(peak):.0f} MiB" if peak else "no sample",
        )
        check(
            "no sign-in code or request line in the container log",
            "code=" not in written and "ebrain-auth" not in written,
        )
        check("no error traceback in the container log", "Traceback" not in written, written[-1500:])
        run("docker", "rm", "-f", NAME)
        provider.terminate()
        supabase("stop")
    print(f"== {len(FAILED)} failed: {FAILED}")
    return 1 if FAILED else 0


def browser_checks(browser, values):
    new = browser.new_context
    owner = new()
    page = owner.new_page()
    started = time.time()
    page.goto(APP, timeout=SLOW)
    check("pilot notice shown before sign-in", shows(page, "Pilot notice."))
    page.locator("#signin").click(timeout=SLOW)
    who = signed_in(page)
    check("sign-in through the web page and its WebSocket", who == "riya-dev", f"{who}, {time.time() - started:.0f}s")
    check("no code or flow left in the address", "code=" not in page.url and "flow=" not in page.url, page.url)

    r = owner.request.get(APP + "/ebrain-auth/start", max_redirects=0, timeout=SLOW)
    url = r.headers["location"]
    while "/ebrain-auth/callback" not in url or "code=" not in url:
        url = httpx.get(url.replace("host.docker.internal", "127.0.0.1"), timeout=60).headers["location"]
    thief = new().new_page()
    thief.goto(url, timeout=SLOW)
    check(
        "a callback copied to another browser creates no session",
        shows(thief, "Sign-in failed") and thief.get_by_text("Signed in as").count() == 0,
    )
    own = owner.new_page()
    own.goto(url, timeout=SLOW)
    check("the starting browser can still finish", signed_in(own) == "riya-dev")

    page.get_by_role("button", name="Sign out").click(timeout=SLOW)
    check(
        "sign-out: the old session is then refused by the API",
        shows(page, "The old session is now refused (HTTP 401)."),
    )

    banned = new().new_page()
    sign_in(banned)
    signed_in(banned)
    admin = {"apikey": values["SERVICE_ROLE_KEY"], "Authorization": f"Bearer {values['SERVICE_ROLE_KEY']}"}
    users = httpx.get(values["API_URL"] + "/auth/v1/admin/users", headers=admin, timeout=60).json()["users"]
    uid = next(u["id"] for u in users if u.get("email") == RIYA["email"])
    httpx.put(
        f"{values['API_URL']}/auth/v1/admin/users/{uid}", headers=admin, json={"ban_duration": "1h"}, timeout=60
    ).raise_for_status()
    banned.get_by_role("button", name="Check session again").click(timeout=SLOW)
    check("a ban ends the open session on its next action", shows(banned, "Your session is no longer active"))
    httpx.put(
        f"{values['API_URL']}/auth/v1/admin/users/{uid}", headers=admin, json={"ban_duration": "none"}, timeout=60
    ).raise_for_status()

    mock("keycloak", id="kc-1", login="riya", email=RIYA["email"], verified=True)
    direct = new()
    target = values["API_URL"] + "/auth/v1/authorize?provider=keycloak&redirect_to=" + APP + "/"
    url = target
    for _ in range(4):
        url = httpx.get(url.replace("host.docker.internal", "127.0.0.1"), timeout=60).headers.get("location", "")
        if url.startswith(APP) or not url:
            break
    two = direct.new_page()
    sign_in(two)
    check("an account that gained a second identity is refused", shows(two, "This account cannot use the pilot"))

    mock(id=2002, login="unverified-dev", email="unverified@example.test", verified=False)
    unverified = new().new_page()
    sign_in(unverified)
    unverified.wait_for_url(re.compile(r"127\.0\.0\.1:8080"), timeout=SLOW)
    unverified.wait_for_timeout(4000)
    check("an unverified GitHub identity gets no session", unverified.get_by_text("Signed in as").count() == 0)

    pages = []
    for n in range(5):
        mock(id=3000 + n, login=f"user{n}", email=f"user{n}@example.test", verified=True)
        tab = new().new_page()
        sign_in(tab)
        signed_in(tab)
        pages.append(tab)
    for tab in pages:
        tab.get_by_role("button", name="Check session again").click(timeout=SLOW)
    check(
        "five signed-in browsers stay usable at once",
        all(signed_in(t) == f"user{n}" for n, t in enumerate(pages)),
        memory(),
    )


if __name__ == "__main__":
    assert urlparse(APP).hostname == "127.0.0.1"
    sys.exit(main())
