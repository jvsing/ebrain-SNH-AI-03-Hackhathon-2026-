"""Memory Mesh, server side: validation, link hardening, no invented data, vendored file integrity."""

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

from ebrain.web.mesh import component, render_mesh

ROOT = Path(__file__).resolve().parents[2]
MESH = ROOT / "ebrain" / "web" / "mesh"
SAMPLE_PATH = ROOT / "docs" / "contracts" / "examples" / "mvp-graph.sample.json"
HOSTILE = '</script><script>window.__pwned=1</script><img src=x onerror="window.__pwned=2">'


def sample() -> dict[str, Any]:
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


class Page:
    """Stands in for the mounted component and the Streamlit calls around it."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, navigate: str | None = None) -> None:
        self.mounts: list[dict[str, Any]] = []
        self.navigate = navigate
        monkeypatch.setattr(component, "_component", lambda: self.mount)

    def mount(self, **kwargs: Any) -> SimpleNamespace:
        self.mounts.append(kwargs)
        return SimpleNamespace(navigate=self.navigate)

    @property
    def graph(self) -> dict[str, Any]:
        return json.loads(self.mounts[-1]["data"]["graph"])


def test_only_payload_records_reach_the_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    page = Page(monkeypatch)
    payload = sample()
    assert render_mesh(payload) is None
    for key in ("nodes", "edges", "clusters"):
        assert [item["id"] for item in page.graph[key]] == [item["id"] for item in payload[key]]
    assert [(e["source"], e["target"], e["kind"], e["grouping"]) for e in page.graph["edges"]] == [
        (e["source"], e["target"], e["kind"], e["grouping"]) for e in payload["edges"]
    ]
    assert page.graph["synthetic"] is True
    assert page.mounts[-1]["data"]["height"] == 640


def test_unchanged_graph_gives_an_identical_message(monkeypatch: pytest.MonkeyPatch) -> None:
    page = Page(monkeypatch)
    render_mesh(sample())
    render_mesh(dict(sample(), generated_at="2026-12-04T09:00:00Z"))
    assert page.mounts[0]["data"] == page.mounts[1]["data"]


@pytest.mark.parametrize(
    "damage",
    [
        lambda p: p["edges"][0].update(target="subject:invented"),
        lambda p: p["edges"][2].update(evidence_ids=[]),
        lambda p: p["edges"][2].update(grouping=True),
        lambda p: p["nodes"][0].update(cluster_id="project:invented"),
        lambda p: p["nodes"][0].update(html="<b>x</b>"),
    ],
)
def test_invalid_payload_is_refused_before_anything_is_drawn(monkeypatch: pytest.MonkeyPatch, damage: Any) -> None:
    page = Page(monkeypatch)
    payload = sample()
    damage(payload)
    with pytest.raises(ValidationError):
        render_mesh(payload)
    assert page.mounts == []


def test_hostile_labels_travel_as_data_only(monkeypatch: pytest.MonkeyPatch) -> None:
    page = Page(monkeypatch)
    payload = sample()
    payload["nodes"][1]["label"] = HOSTILE
    payload["nodes"][1]["detail"] = HOSTILE
    payload["clusters"][0]["label"] = HOSTILE
    render_mesh(payload)
    assert page.graph["nodes"][1]["label"] == HOSTILE
    assert page.graph["nodes"][1]["detail"] == HOSTILE
    assert page.graph["clusters"][0]["label"] == HOSTILE
    # The script and style that Streamlit runs are the same for every payload.
    assert "__pwned" not in component.component_js()
    assert "__pwned" not in component.APP_CSS.read_text(encoding="utf-8")
    assert set(page.mounts[-1]) == {"key", "data", "width", "height", "on_navigate_change"}


def test_own_script_has_no_html_sink() -> None:
    script = component.APP_JS.read_text(encoding="utf-8")
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function("):
        assert sink not in script, sink
    # The library renders its tooltips as HTML: they must stay empty, and it must never be handed a label.
    assert '.nodeLabel(() => "").linkLabel(() => "")' in script
    assert "simNodes = model.nodes.map((_, id) => ({ id }));" in script


@pytest.mark.parametrize("path", ["/?memory=abc", "/evidence/1?x=%2F%2F#top", "/"])
def test_same_origin_paths_are_kept(path: str) -> None:
    assert component.safe_open_path(path) == path


@pytest.mark.parametrize(
    "path",
    [
        None,
        "",
        "//evil.example/x",
        "https://evil.example/x",
        "javascript:alert(1)",
        "data:text/html,x",
        "evidence/1",
        "?memory=1",
        "/\\evil.example",
        "\\\\evil.example",
        "/\t/evil.example",
        "/\n/evil.example",
        " //evil.example",
        "/?memory=a b",
        "/" + "a" * 3000,
    ],
)
def test_other_paths_are_rejected(path: str | None) -> None:
    assert component.safe_open_path(path) is None


def test_rejected_link_is_removed_and_flagged(monkeypatch: pytest.MonkeyPatch) -> None:
    page = Page(monkeypatch)
    payload = sample()
    payload["nodes"][1]["open_path"] = "//evil.example/steal"
    render_mesh(payload)
    nodes = page.graph["nodes"]
    assert (nodes[1]["open_path"], nodes[1]["open_path_rejected"]) == (None, True)
    assert nodes[2]["open_path_rejected"] is False
    assert nodes[0]["open_path_rejected"] is False
    assert "evil.example" not in page.mounts[-1]["data"]["graph"]


def test_offered_evidence_link_is_returned_to_the_host_page(monkeypatch: pytest.MonkeyPatch) -> None:
    target = sample()["nodes"][1]["open_path"]
    Page(monkeypatch, navigate=target)
    assert render_mesh(sample()) == {"memory": ["00000000-0000-0000-0000-000000000101"]}


@pytest.mark.parametrize("target", ["/?memory=not-offered", "//evil.example", 7, ["/?memory=1"]])
def test_browser_cannot_choose_its_own_destination(monkeypatch: pytest.MonkeyPatch, target: Any) -> None:
    Page(monkeypatch, navigate=target)
    assert render_mesh(sample()) is None


@pytest.mark.parametrize("path", ["/evidence/1", "/?memory=1#x", "/", "/?embed=true"])
def test_links_that_are_not_root_queries_are_left_to_the_browser(path: str) -> None:
    assert component.in_app_query(path, {"nodes": [{"open_path": path}]}) is None


def _empty_app() -> None:
    from ebrain.web.mesh import render_mesh

    render_mesh(
        {
            "revision": 0,
            "generated_at": "2026-12-03T12:00:00Z",
            "nodes": [],
            "edges": [],
            "clusters": [],
            "synthetic": True,
            "truncated": True,
        }
    )


def _sample_app(path: str) -> None:
    import json
    from pathlib import Path

    from ebrain.web.mesh import render_mesh

    render_mesh(json.loads(Path(path).read_text(encoding="utf-8")))


def test_empty_graph_is_said_plainly() -> None:
    app = AppTest.from_function(_empty_app).run()
    assert not app.exception
    assert [item.value for item in app.info] == [component.EMPTY_TEXT]
    assert any(component.SYNTHETIC_TEXT in item.value for item in app.markdown)
    assert [item.value for item in app.caption] == [component.TRUNCATED_TEXT]


def test_component_mounts_in_streamlit() -> None:
    app = AppTest.from_function(_sample_app, args=(str(SAMPLE_PATH),), default_timeout=30).run()
    assert not app.exception
    assert not app.info
    app.run()
    assert not app.exception


def test_vendored_library_matches_its_record() -> None:
    record = (MESH / "vendor" / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([^`]+)` \| `[^`]+` \| (\d+) \| `([0-9a-f]{64})` \|$", record, re.MULTILINE)
    assert [name for name, _, _ in rows] == ["3d-force-graph.min.js", "LICENSE.3d-force-graph"]
    for name, size, digest in rows:
        data = (MESH / "vendor" / name).read_bytes()
        assert (len(data), hashlib.sha256(data).hexdigest()) == (int(size), digest), name
    assert component.VENDOR_JS.read_text(encoding="utf-8").startswith("// Version 1.80.1 3d-force-graph")


def test_module_loads_nothing_from_elsewhere() -> None:
    for source in (component.APP_JS, component.APP_CSS):
        text = source.read_text(encoding="utf-8")
        assert not re.search(r"https?:|@import|url\(|\bfetch\(|XMLHttpRequest|WebSocket|\bimport\(", text), source.name


def test_palette_is_monochrome() -> None:
    text = component.APP_CSS.read_text(encoding="utf-8") + component.APP_JS.read_text(encoding="utf-8")
    colours = [tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)) for h in re.findall(r"#([0-9a-fA-F]{6})\b", text)] + [
        tuple(int(v) for v in match)
        for match in re.findall(r"(?:rgba?\(|rgb: \[|\? \[|: \[|rgba\(\[)(\d{1,3}), ?(\d{1,3}), ?(\d{1,3})", text)
    ]
    assert len(colours) > 40
    assert [c for c in colours if max(c) - min(c) > 16] == []


def test_every_bundled_package_listed_has_its_licence_text() -> None:
    notices = (MESH / "vendor" / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    listed = re.findall(r"^\| `([^`]+)` \| ([0-9][\w.\-]*) \|", notices, re.MULTILINE)
    texts = dict(re.findall(r"^### (\S+ \S+)\n\n~~~~text\n(.*?)\n~~~~$", notices, re.MULTILINE | re.DOTALL))
    assert len(listed) == 34
    for name, version in listed:
        assert re.search(r"(?i)copyright|permission", texts[f"{name} {version}"]), name
