"""Memory Mesh, server side: validation, link hardening, no invented data, no third-party code."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

from ebrain.contracts import views
from ebrain.web.mesh import component, render_mesh

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = (component.SCENE_JS, component.APP_JS)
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
    callbacks = {f"on_{name}_change" for name in ("navigate", "find", "open", "close")}
    assert set(page.mounts[-1]) == {"key", "data", "width", "height", *callbacks}


def test_own_scripts_have_no_html_sink() -> None:
    for source in SCRIPTS:
        script = source.read_text(encoding="utf-8")
        for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function("):
            assert sink not in script, f"{source.name}: {sink}"
    assert component.component_js() == "\n".join(source.read_text(encoding="utf-8") for source in SCRIPTS)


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


def test_without_find_or_detail_the_browser_gets_null(monkeypatch: pytest.MonkeyPatch) -> None:
    page = Page(monkeypatch)
    render_mesh(sample())
    data = page.mounts[-1]["data"]
    assert set(data) == {"graph", "height", "find", "detail"}
    assert (data["find"], data["detail"]) == (None, None)


def found(**links: Any) -> dict[str, Any]:
    answer = {"memory_id": "x", "title": HOSTILE, "open_path": links.get("answer", "/?memory=answered"), "quotes": []}
    return {"seq": 1, "answers": [answer], "evidence_path": links.get("evidence", "/?snapshot=stored")}


def test_find_and_detail_travel_as_data_with_their_links_hardened(monkeypatch: pytest.MonkeyPatch) -> None:
    page = Page(monkeypatch)
    given, detail = found(), {"seq": 2, "memory_id": "y", "open_path": "/?memory=opened", "title": HOSTILE}
    render_mesh(sample(), find=given, detail=detail)
    data = page.mounts[-1]["data"]
    assert json.loads(data["find"]) == given and json.loads(data["detail"]) == detail
    bad = found(answer="//evil.example/a", evidence="https://evil.example/b")
    render_mesh(sample(), find=bad, detail=detail | {"open_path": "/\\evil.example"})
    data = page.mounts[-1]["data"]
    assert "evil.example" not in data["find"] + data["detail"]
    sent = json.loads(data["find"])
    assert sent["evidence_path"] is None and sent["answers"][0]["open_path"] is None
    assert json.loads(data["detail"])["open_path"] is None
    assert bad["answers"][0]["open_path"] == "//evil.example/a"  # the caller's object is not changed
    message = {"seq": 3, "message": "That search could not be run."}
    render_mesh(sample(), find=message, detail={"seq": 4, "memory_id": "y", "message": "gone"})
    assert json.loads(page.mounts[-1]["data"]["find"]) == message


@pytest.mark.parametrize(
    ("target", "query"),
    [
        ("/?memory=answered", {"memory": ["answered"]}),
        ("/?snapshot=stored", {"snapshot": ["stored"]}),
        ("/?memory=opened", {"memory": ["opened"]}),
        ("/?memory=somewhere-else", None),
        ("//evil.example/a", None),
    ],
)
def test_only_links_offered_now_are_followed(
    monkeypatch: pytest.MonkeyPatch, target: str, query: dict[str, list[str]] | None
) -> None:
    Page(monkeypatch, navigate=target)
    detail = {"seq": 2, "memory_id": "y", "open_path": "/?memory=opened"}
    assert render_mesh(sample(), find=found(), detail=detail) == query
    assert render_mesh(sample()) is None  # not offered once the find and the detail are gone


QUESTION = {"question": "SYNTHETIC question", "project": None, "scope": {}}
MEMORY = "00000000-0000-0000-0000-00000000010a"


def test_well_shaped_requests_of_the_browser_become_events() -> None:
    asked = component.parse_event("find", QUESTION | {"project": "shop", "scope": {"environment": "production"}})
    assert asked is not None and asked.kind == "find" and isinstance(asked.value, views.AskRequest)
    assert (asked.value.question, asked.value.project, asked.value.scope) == (
        "SYNTHETIC question",
        "shop",
        {"environment": "production"},
    )
    assert asked.value.valid_at is None and asked.value.known_at is None
    assert component.parse_event("open", MEMORY) == component.MeshEvent("open", UUID(MEMORY))
    for word in ("find", "detail"):
        assert component.parse_event("close", word) == component.MeshEvent("close", word)


@pytest.mark.parametrize(
    "value",
    [
        None,
        "SYNTHETIC question",
        ["question", "project", "scope"],
        {"question": "q", "project": None},
        QUESTION | {"extra": 1},
        QUESTION | {"valid_at": "2026-01-01T00:00:00Z"},
        QUESTION | {"question": "x" * 501},
        QUESTION | {"question": "   "},
        QUESTION | {"question": 7},
        QUESTION | {"project": 7},
        QUESTION | {"project": "\ud800"},  # a lone surrogate, which no request can carry
        QUESTION | {"scope": None},
        QUESTION | {"scope": {f"k{n}": "v" for n in range(9)}},
        QUESTION | {"scope": {"environment": ""}},
    ],
)
def test_a_badly_shaped_search_is_reported_invalid(value: Any) -> None:
    assert component.parse_event("find", value) == component.MeshEvent("invalid", "find")


@pytest.mark.parametrize(
    "value",
    [None, 7, "", "not-an-id", MEMORY.upper(), f" {MEMORY}", MEMORY.replace("-", ""), f"urn:uuid:{MEMORY}", [MEMORY]],
)
def test_only_a_canonical_id_opens_a_memory(value: Any) -> None:
    assert component.parse_event("open", value) == component.MeshEvent("invalid", "open")


@pytest.mark.parametrize(("name", "value"), [("close", "everything"), ("close", None), ("close", 1), ("other", "x")])
def test_anything_else_is_dropped(name: str, value: Any) -> None:
    assert component.parse_event(name, value) is None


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


def test_module_loads_nothing_from_elsewhere() -> None:
    for source in (*SCRIPTS, component.APP_CSS):
        text = source.read_text(encoding="utf-8")
        assert not re.search(r"https?:|@import|url\(|\bfetch\(|XMLHttpRequest|WebSocket|\bimport\(", text), source.name


def test_palette_is_monochrome_apart_from_the_one_accent() -> None:
    text = "".join(source.read_text(encoding="utf-8") for source in (*SCRIPTS, component.APP_CSS))
    colours = [tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)) for h in re.findall(r"#([0-9a-fA-F]{6})\b", text)] + [
        tuple(int(v) for v in match)
        for match in re.findall(r'(?:rgba?\(|\[|"|= )(\d{1,3}), ?(\d{1,3}), ?(\d{1,3})(?=[,)\]"])', text)
    ]
    assert len(colours) > 10
    accent = (127, 212, 255)  # #7fd4ff: find results, selection and focus only
    assert accent in colours
    assert [c for c in colours if c != accent and max(c) - min(c) > 16] == []


def test_the_layout_hash_spreads_ids(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed")
    probe = tmp_path / "probe.js"
    probe.write_text(
        component.SCENE_JS.read_text(encoding="utf-8")
        + """
const ids = Array.from({ length: 4000 }, (_, i) => `memory:${i}`);
const rows = ["u", "t", "r"].map((salt) => ids.map((id) => EBrainScene.hash(id, salt)));
const mean = (v) => v.reduce((a, b) => a + b, 0) / v.length;
const corr = (a, b) => {
  const [ma, mb] = [mean(a), mean(b)];
  let n = 0, da = 0, db = 0;
  a.forEach((v, i) => { n += (v - ma) * (b[i] - mb); da += (v - ma) ** 2; db += (b[i] - mb) ** 2; });
  return Math.abs(n / Math.sqrt(da * db));
};
console.log(Math.max(corr(rows[0], rows[1]), corr(rows[0], rows[2]), corr(rows[1], rows[2])));
""",
        encoding="utf-8",
    )
    done = subprocess.run([node, str(probe)], capture_output=True, text=True, check=True, timeout=60)
    assert float(done.stdout) < 0.05
