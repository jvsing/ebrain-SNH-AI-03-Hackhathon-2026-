"""Repository reading against a stand-in GitHub: ownership, caps, secrets, hostile names and memory."""

import io
import os
import tarfile
import tracemalloc

import httpx
import pytest
from api_world import Service

from ebrain.imports import github

SHA = "a" * 40
TOKEN = "ghp_" + "b2" * 18


def archive(files, *, links=()):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz", format=tarfile.PAX_FORMAT, pax_headers={"comment": SHA}) as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(f"shop-main/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for name in links:
            info = tarfile.TarInfo(f"shop-main/{name}")
            info.type, info.linkname = tarfile.SYMTYPE, "/etc/passwd"
            tar.addfile(info)
    return out.getvalue()


def client(blob=b"", *, status=200, **repository):
    meta = {"private": False, "fork": False, "owner": {"login": "Rahul"}, "default_branch": "main", "size": 10}

    def handle(request):
        if request.url.host == "api.github.com":
            return httpx.Response(status, json=meta | repository)
        return httpx.Response(200, content=blob)

    return httpx.Client(transport=httpx.MockTransport(handle))


def read(http, repository="rahul/shop", login="rahul"):
    return github.fetch(repository, login, http=http, pause=0)


@pytest.mark.parametrize(
    "options,code",
    [
        ({"owner": {"login": "famous"}}, "NOT_YOUR_REPOSITORY"),
        ({"private": True}, "REPOSITORY_NOT_FOUND"),
        ({"fork": True}, "FORK_REFUSED"),
        ({"status": 403}, "GITHUB_BUSY"),
        ({"status": 404}, "REPOSITORY_NOT_FOUND"),
        ({"status": 502}, "GITHUB_UNAVAILABLE"),
    ],
)
def test_repositories_that_are_refused(options, code):
    with pytest.raises(github.GitHubRefused) as refused:
        read(client(**options))
    assert refused.value.code == code


def test_only_documents_are_read_and_the_rest_is_reported():
    blob = archive(
        {
            "README.md": b"# Shop\nThe Shop uses PostgreSQL.",
            "docs/adr/0001-database.md": b"Decision: PostgreSQL.",
            "src/app.py": b"print(1)",
            ".env": f"TOKEN={TOKEN}".encode(),
            "docs/secrets.md": b"never read",
            "node_modules/x/README.md": b"dependency",
            "docs/binary.md": b"\x00\x01",
            "docs/model.md": b"version https://git-lfs.github.com/spec/v1",
            "docs/run.ipynb": b"{}",
            "docs/../../escape.md": b"harmless label only",
        },
        links=["docs/link.md"],
    )
    found = read(client(blob))
    kept = {part.source_label for part in found.parts}
    assert {"README.md", "docs/adr/0001-database.md"} <= kept
    assert not any(name in kept for name in (".env", "src/app.py", "docs/secrets.md", "docs/link.md"))
    assert TOKEN not in str(found.parts)
    assert found.parts[0].origin_ref == f"github:rahul/shop@{SHA}:README.md"
    assert "secret-like name" in " ".join(found.skipped) and "binary" in " ".join(found.skipped)


def test_caps_stop_a_large_repository_without_using_much_memory():
    big = os.urandom(150_000).hex().encode()  # barely compresses
    blob = archive({f"docs/{n:03}.md": big for n in range(150)})
    http = client(blob)
    tracemalloc.start()
    found = read(http)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert len(found.parts) <= github.MAX_FILES
    assert sum(len(part.content) for part in found.parts) <= github.MAX_TEXT
    assert any("over the text limit" in entry for entry in found.skipped)
    # The download exists once in the stand-in client; reading it must not multiply it.
    assert peak < 64_000_000, peak


def test_an_empty_repository_is_normal():
    assert read(client(size=0)).parts == []


def test_a_repository_import_is_staged_for_the_agent_and_a_reimport_adds_nothing(api_database, monkeypatch):
    service = Service(api_database, EBRAIN_IMPORT="on")
    user = service.user()
    login = user.get("/v1/me")["github_login"]
    blob = archive({"README.md": b"# Shop\nThe Shop uses PostgreSQL."})
    real = github.fetch
    monkeypatch.setattr(
        github, "fetch", lambda repo, who: real(repo, who, http=client(blob, owner={"login": login}), pause=0)
    )
    body = {"kind": "GITHUB", "label": "rahul/shop", "project": "shop", "parser_version": "github-1"}

    def stage():
        job = user.ok("POST", "/v1/imports", json=body)["id"]
        return job, user.ok("POST", f"/v1/imports/{job}/github", json={"repository": "rahul/shop"})

    job, view = stage()
    assert view["status"] == "WAITING_AGENT" and view["parts_total"] == 1
    found = user.ok("POST", "/v1/imports/next-part")
    quote = "The Shop uses PostgreSQL."
    candidate = {
        "subject": "Shop",
        "predicate": "database",
        "value": "PostgreSQL",
        "evidence_ref": "p",
        "excerpt": quote,
    }
    path = f"/v1/imports/parts/{found['part_id'][4:]}/extraction"
    user.ok("POST", path, json={"candidates": [candidate]})
    user.ok("POST", f"/v1/imports/{job}/save", json={})
    trust = service.rows("select trust_class from ebrain.evidence_item where workspace_id = %s", user.workspace_id)
    assert trust == [("UNVERIFIED",)]
    _, again = stage()
    assert again["reason"] == "ALREADY_IMPORTED"
