"""The downloadable command-line package: exactly what the tool imports, nothing of the server, and installable."""

import ast
import base64
import hashlib
import io
import os
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

from ebrain.web import cli_package

ROOT = Path(__file__).resolve().parents[2]


def members() -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(cli_package.build())) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def source_of(module: str) -> str | None:
    base = Path(*module.split("."))
    if (ROOT / base).with_suffix(".py").is_file():
        return base.with_suffix(".py").as_posix()
    if (ROOT / base / "__init__.py").is_file():
        return (base / "__init__.py").as_posix()
    return None


def imported(path: str) -> set[str]:
    """The files of this project that a file imports, with the packages they sit in."""
    package = path.removesuffix(".py").split("/")[:-1]
    names: list[str] = []
    for node in ast.walk(ast.parse((ROOT / path).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                prefix = package[: len(package) - node.level + 1]
                base = ".".join([*prefix, base] if base else prefix)
            names += [base, *(f"{base}.{alias.name}" for alias in node.names)]
    found: set[str] = set()
    for name in names:
        parts = name.split(".")
        if parts[0] == "ebrain":
            found |= {file for i in range(len(parts)) if (file := source_of(".".join(parts[: i + 1])))}
    return found


def test_the_package_lists_exactly_what_the_command_line_tool_imports() -> None:
    needed: set[str] = set()
    todo = ["ebrain/__init__.py", "ebrain/cli/__init__.py", "ebrain/cli/__main__.py", "ebrain/cli/main.py"]
    while todo:
        path = todo.pop()
        if path not in needed:
            needed.add(path)
            todo += imported(path)
    assert sorted(needed) == sorted(cli_package.FILES)


def test_the_package_holds_no_server_code_and_nothing_else() -> None:
    names = set(members())
    info = {name for name in names if name.startswith("ebrain-")}
    assert names - info == set(cli_package.FILES)
    assert {name.split("/")[1] for name in info} == {"METADATA", "WHEEL", "entry_points.txt", "RECORD"}
    forbidden = ("ebrain/api/", "ebrain/db/", "ebrain/engine/", "ebrain/web/", "ebrain/server.py", "ebrain/runtime.py")
    assert not [name for name in names if name.startswith(forbidden)]
    for name, data in members().items():
        assert b"sb_secret_" not in data or name == "ebrain/settings.py"  # which only recognises and refuses one
        assert b"postgresql://" not in data and b"eyJ" not in data, name


def test_the_package_is_the_source_unchanged_and_always_the_same_bytes() -> None:
    found = members()
    for name in cli_package.FILES:
        assert found[name] == (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    first = cli_package.build()
    cli_package.build.cache_clear()
    assert cli_package.build() == first


def test_every_file_is_recorded_with_its_digest() -> None:
    found = members()
    record = next(data for name, data in found.items() if name.endswith("/RECORD")).decode().splitlines()
    listed = {line.split(",")[0]: line.split(",")[1:] for line in record}
    assert set(listed) == set(found)
    for name, data in found.items():
        if not name.endswith("/RECORD"):
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            assert listed[name] == [f"sha256={digest}", str(len(data))], name


def test_the_requirements_are_those_of_the_project() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert list(cli_package.REQUIREMENTS) == project["dependencies"]
    assert cli_package.FILE_NAME == f"ebrain-{project['version']}-py3-none-any.whl"


def test_the_tool_runs_from_the_package_alone(tmp_path: Path) -> None:
    """Unpacked as an installer would, with nothing else of this project on the path."""
    with zipfile.ZipFile(io.BytesIO(cli_package.build())) as archive:
        archive.extractall(tmp_path / "site")
    probe = (
        "import sys, runpy; sys.path.insert(0, sys.argv[1]); import ebrain, ebrain.mcp.server, ebrain.cli.account; "
        "assert ebrain.__file__.startswith(sys.argv[1]), ebrain.__file__; "
        "sys.argv = ['ebrain', 'setup', '--server', 'https://synthetic.invalid']; "
        "runpy.run_module('ebrain.cli', run_name='__main__')"
    )
    environment = {**os.environ, "EBRAIN_CLI_HOME": str(tmp_path / "home"), "PYTHONPATH": ""}
    done = subprocess.run(
        [sys.executable, "-P", "-c", probe, str(tmp_path / "site")],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if "ebrain.__file__" in done.stderr and "AssertionError" in done.stderr:
        pytest.fail(f"the project copy was imported instead of the package: {done.stderr[-300:]}")
    assert done.returncode == 0, done.stderr[-800:]
    assert "mcp_servers.ebrain" in done.stdout and "https://synthetic.invalid" in done.stdout
