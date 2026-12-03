"""Renders a migration range to plain SQL for the Supabase SQL Editor: python scripts/render_sql.py base:0001"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = "-- Generated from ebrain/db/migrations by scripts/render_sql.py. Run once, as one statement batch.\n"


def render(revisions: str) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", revisions, "--sql"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return HEADER + result.stdout.replace("\r\n", "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.stdout.write(render(sys.argv[1]))
