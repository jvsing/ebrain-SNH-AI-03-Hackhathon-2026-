"""The public one-command installer (SCR-026): what is served, and that nothing but the address enters it."""

import io
import shutil
import subprocess
import zipfile

import pytest
from starlette.applications import Starlette
from starlette.testclient import TestClient

from ebrain.web import cli_package, installer

SERVER = "https://ebrain.synthetic.invalid"


def client(server: str = SERVER) -> TestClient:
    return TestClient(Starlette(routes=installer.routes(server)))


def test_exactly_three_addresses_are_added() -> None:
    paths = sorted(route.path for route in installer.routes(SERVER))
    assert paths == ["/connect.ps1", "/connect.sh", "/download/ebrain-0.1.0-py3-none-any.whl"]


@pytest.mark.parametrize("path", ["/connect.ps1", "/connect.sh"])
def test_a_script_names_this_service_and_its_package_only(path: str) -> None:
    response = client().get(path)
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/plain")
    text = response.text
    assert SERVER in text and installer.PACKAGE_PATH in text and installer.UV_VERSION in text
    assert "ebrain.cli connect --server" in text and "@" not in text.replace('"$@"', "")
    addresses = {part for part in text.replace('"', " ").split() if part.startswith("http")}
    assert addresses == {SERVER, f"https://astral.sh/uv/{installer.UV_VERSION}/install.{path.rsplit('.', 1)[1]}"}
    assert text.isascii()


def test_the_request_cannot_change_the_address_in_a_script() -> None:
    response = client().get("/connect.ps1?server=https://evil.example", headers={"host": "evil.example"})
    assert "evil.example" not in response.text and SERVER in response.text


@pytest.mark.parametrize(
    "address",
    ["", "https://a.example/path", 'https://a.example"; rm -rf /; "', "https://a.example\nwhoami", "ftp://a.example"],
)
def test_an_address_that_could_be_more_than_an_address_is_never_written(address: str) -> None:
    for path in ("/connect.ps1", "/connect.sh"):
        response = client(address).get(path)
        assert response.status_code == 503 and "whoami" not in response.text and "rm -rf" not in response.text


def test_the_package_is_the_built_one_and_needs_no_sign_in() -> None:
    response = client().get(installer.PACKAGE_PATH)
    assert response.status_code == 200 and response.content == cli_package.build()
    assert response.headers["content-disposition"] == f'attachment; filename="{cli_package.FILE_NAME}"'
    assert "ebrain/cli/connect.py" in zipfile.ZipFile(io.BytesIO(response.content)).namelist()
    assert client().post(installer.PACKAGE_PATH).status_code == 405


def test_the_scripts_parse(tmp_path) -> None:
    shell = shutil.which("bash") or shutil.which("sh")
    powershell = shutil.which("powershell") or shutil.which("pwsh")
    if not shell and not powershell:
        pytest.skip("no shell to check with")
    if shell:
        file = tmp_path / "connect.sh"
        file.write_text(installer.script(installer.UNIX_SCRIPT, SERVER), encoding="utf-8", newline="\n")
        done = subprocess.run([shell, "-n", file.name], cwd=tmp_path, capture_output=True, text=True, timeout=60)
        assert done.returncode == 0, done.stderr
    if powershell:
        file = tmp_path / "connect.ps1"
        file.write_text(installer.script(installer.WINDOWS_SCRIPT, SERVER), encoding="utf-8")
        check = (
            "$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile("
            f"'{file}', [ref]$null, [ref]$e); if ($e) {{ $e | Out-String; exit 1 }}"
        )
        done = subprocess.run(
            [powershell, "-NoProfile", "-Command", check], capture_output=True, text=True, timeout=120
        )
        assert done.returncode == 0, done.stdout + done.stderr
