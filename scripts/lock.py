"""Rewrites requirements.lock and requirements-dev.lock from the .txt files. Needs `uv` on the PATH.

    python scripts/lock.py             keep the locked versions, add or drop what the .txt files changed
    python scripts/lock.py --upgrade   take newer versions of the unpinned (transitive) packages

Run the whole test suite and build the image after either.
"""

import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCKS = (("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock"))


def main() -> int:
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--upgrade", action="store_true")
    upgrade = options.parse_args().upgrade
    uv = shutil.which("uv")
    if uv is None:
        print("uv is not installed: see https://docs.astral.sh/uv/")
        return 1
    for source, lock in LOCKS:
        command = [uv, "pip", "compile", source, "--universal", "--python-version", "3.12", "--generate-hashes"]
        command += ["--no-annotate", "--custom-compile-command", "python scripts/lock.py", "--output-file", lock]
        if upgrade:
            command.append("--upgrade")
        subprocess.run(command, cwd=ROOT, check=True)  # fixed arguments only
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
