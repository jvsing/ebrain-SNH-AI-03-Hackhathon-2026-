"""Production database steps of the release, run by the owner. Asks for the database password once.

    python scripts/release_db.py backup     read only: dump, restore into a throwaway local server, compare counts
    python scripts/release_db.py migrate    applies 0003 and 0004, only after a verified backup and a typed word

The host and project come from <home>/.ebrain/ebrain.env. The password is never stored or printed.
"""

import argparse
import getpass
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]
import envfile  # noqa: E402

DUMP = envfile.SECRETS_DIR / "before-0003.dump"
VERIFIED = envfile.SECRETS_DIR / "before-0003.verified"
CLIENT = Path("C:/Program Files/PostgreSQL/17/bin")
LOCAL_PORT = "55499"
COUNTS = (
    "select table_name || '=' || (xpath('/row/c/text()', query_to_xml(format('select count(*) c from ebrain.%I', "
    "table_name), false, true, '')))[1]::text from information_schema.tables "
    "where table_schema = 'ebrain' and table_type = 'BASE TABLE' order by table_name"
)


def run(program: Path, *args: str, env: dict[str, str]) -> str:
    done = subprocess.run([str(program), *args], env=env, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise SystemExit(f"STOPPED: {program.stem} failed:\n{done.stderr.strip()[:1500]}")
    return done.stdout.strip()


def connection(options: argparse.Namespace) -> tuple[list[str], dict[str, str]]:
    host, port, user = options.host, options.port, options.user
    env = dict(os.environ)
    if not host:
        url = urlsplit(envfile.load()["DATABASE_URL"])
        host, port = url.hostname or "", str(url.port or 5432)
        user = "postgres." + (url.username or "").partition(".")[2]
        env["PGSSLMODE"] = "require"
        env["PGPASSWORD"] = getpass.getpass("Production DATABASE password (nothing is shown while typing): ")
    return ["-h", host, "-p", port, "-U", user, "-d", options.database], env


def query(at: list[str], env: dict[str, str], sql: str) -> str:
    return run(options_client / "psql.exe", *at, "-X", "-At", "-v", "ON_ERROR_STOP=1", "-c", sql, env=env)


def restored_counts(server: Path) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    with tempfile.TemporaryDirectory(dir=envfile.SECRETS_DIR, ignore_cleanup_errors=True) as folder:
        data = Path(folder) / "data"
        run(server / "initdb.exe", "-D", str(data), "-U", "postgres", "-A", "trust", "-E", "UTF8", env=env)
        control = [str(server / "pg_ctl.exe"), "-D", str(data)]
        start = [*control, "-w", "-l", str(Path(folder) / "log"), "-o", f"-p {LOCAL_PORT} -h 127.0.0.1", "start"]
        if subprocess.run(start, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            raise SystemExit("STOPPED: the local check server did not start")
        try:
            local = ["-h", "127.0.0.1", "-p", LOCAL_PORT, "-U", "postgres", "-d", "postgres"]
            query(local, env, "create role ebrain_app")
            run(
                options_client / "pg_restore.exe",
                *local,
                "--no-owner",
                "--no-privileges",
                "--exit-on-error",
                str(DUMP),
                env=env,
            )
            return query(local, env, COUNTS)
        finally:
            subprocess.run([*control, "-m", "immediate", "stop"], env=env, stdout=subprocess.DEVNULL)


def backup(options: argparse.Namespace) -> None:
    server = options.server_bin or next(Path(tempfile.gettempdir()).glob("ebrain-pg17-*/package/native/bin"), None)
    if server is None or not (server / "initdb.exe").exists():
        raise SystemExit("STOPPED: no local PostgreSQL server for the restore check. Ask your agent.")
    envfile.require_private_location()
    VERIFIED.unlink(missing_ok=True)
    if DUMP.exists():
        shutil.copy2(DUMP, DUMP.with_suffix(".previous"))
    at, env = connection(options)
    if query(at, env, "select rolbypassrls or rolsuper from pg_roles where rolname = current_user") != "t":
        raise SystemExit("STOPPED: this login cannot read every row, so a backup would be incomplete")
    before = query(at, env, COUNTS)
    run(options_client / "pg_dump.exe", *at, "--schema=ebrain", "--format=custom", "--file", str(DUMP), env=env)
    after = restored_counts(server)
    print(after)
    if before != after or query(at, env, COUNTS) != before:
        raise SystemExit("STOPPED: restored counts differ (or data changed meanwhile). Run backup again.")
    VERIFIED.write_text(f"{DUMP.stat().st_size}\n{before}\n", encoding="utf-8")
    print(f"BACKUP VERIFIED: {DUMP} ({DUMP.stat().st_size} bytes) restores with identical row counts.")


def migrate(options: argparse.Namespace) -> None:
    if not VERIFIED.exists() or not DUMP.exists() or VERIFIED.read_text().split()[0] != str(DUMP.stat().st_size):
        raise SystemExit("STOPPED: run the backup step first")
    at, env = connection(options)
    baseline = "select value from ebrain.app_meta where key = 'baseline'"
    found = query(at, env, baseline)
    pending = {"0002": ["0003", "0004"], "0003": ["0004"], "0004": []}.get(found)
    if pending is None:
        raise SystemExit(f"STOPPED: unexpected baseline {found}")
    if pending and input(f"Baseline is {found}. Type MIGRATE to apply {', '.join(pending)}: ") != "MIGRATE":
        raise SystemExit("Nothing was changed.")
    for step in pending:
        file = ROOT / "deploy" / "sql" / f"{step}.sql"
        run(options_client / "psql.exe", *at, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-f", str(file), env=env)
        print(f"applied {step}")
    if query(at, env, baseline) != "0004":
        raise SystemExit("STOPPED: baseline is not 0004")
    print("BASELINE 0004")


def main() -> None:
    global options_client
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["backup", "migrate"])
    parser.add_argument("--host", help="local rehearsal only; production is read from ebrain.env")
    parser.add_argument("--port", default="5432")
    parser.add_argument("--user", default="postgres")
    parser.add_argument("--database", default="postgres")
    parser.add_argument("--client-bin", type=Path, default=CLIENT)
    parser.add_argument("--server-bin", type=Path)
    options = parser.parse_args()
    options_client = options.client_bin
    {"backup": backup, "migrate": migrate}[options.step](options)


options_client = CLIENT

if __name__ == "__main__":
    main()
