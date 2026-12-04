"""Measure and record the Mesh V2 visual prototype (synthetic data), on this computer's GPU.

Run `python scripts/build_mesh_prototype.py` first. Writes screenshots, `figures.json` and
`prototype.webm` to `prototypes/mesh-v2/dist/`. Exits non-zero on a page error, a network request or a
failed measurement. The look itself is the owner's judgement.
"""

# ruff: noqa: E501  (most long lines are JavaScript evaluated in the page)

import json
import math
import shutil
import statistics
import sys
import tempfile
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "prototypes" / "mesh-v2" / "dist"
PAGE = DIST / "mesh-prototype.html"
GPU = ["--use-gl=angle", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]
VIEWPORT = {"width": 1280, "height": 790}  # a 640 px stage, as in the application
DEFAULT_VIEW = (
    "()=>{const s=proto.scene;s.setAutoRotate(false);s.light(null);s.restore({yaw:0,pitch:0.25,zoom:1,target:[0,0,0]})}"
)

# Samples one value on every animation frame for a while.
SAMPLE = """([expression, ms]) => new Promise((done) => {
  const read = new Function(`return (${expression});`); const out = []; const start = performance.now();
  const step = (now) => { out.push([now - start, read()]); if (now - start < ms) requestAnimationFrame(step); else done(out); };
  requestAnimationFrame(step);
})"""

CURSOR = """
addEventListener('DOMContentLoaded', () => {
  const dot = document.createElement('div');
  dot.style.cssText = 'position:fixed;width:14px;height:14px;margin:-7px;border:2px solid #fff;border-radius:50%;'
    + 'pointer-events:none;z-index:9;left:-30px;top:0;box-shadow:0 0 4px #000';
  document.body.appendChild(dot);
  addEventListener('pointermove', (e) => { dot.style.left = e.clientX + 'px'; dot.style.top = e.clientY + 'px'; }, true);
  addEventListener('pointerdown', () => { dot.style.background = 'rgba(255,255,255,.7)'; }, true);
  addEventListener('pointerup', () => { dot.style.background = 'none'; }, true);
});
"""

problems: list[str] = []


def check(figures: dict[str, Any], key: str, passed: bool, detail: str) -> None:
    figures[key] = {"result": "PASS" if passed else "FAIL", "detail": detail}
    print(f"{key:<6} {'PASS' if passed else 'FAIL'}  {detail}")
    if not passed:
        problems.append(f"{key}: {detail}")


def open_page(browser: Browser, query: str = "", **context: Any) -> Page:
    page = browser.new_context(viewport=VIEWPORT, **context).new_page()
    page.on("pageerror", lambda error: problems.append(f"page error: {error}"))
    page.on("console", lambda m: problems.append(f"console: {m.text}") if m.type == "error" else None)
    page.on(
        "request",
        lambda r: None if r.url.startswith(("file:", "data:")) else problems.append(f"network request: {r.url}"),
    )
    if "record_video_dir" in context:
        page.add_init_script(CURSOR)
    page.goto(PAGE.as_uri() + query)
    page.wait_for_selector("body[data-state=ready]")
    page.wait_for_timeout(700)
    return page


def point(page: Page, record: str) -> tuple[float, float]:
    box = page.locator("#mesh").bounding_box()
    place = page.evaluate("(id)=>proto.scene.screenPosition(id)", record)
    assert box and place, record
    return box["x"] + place["x"], box["y"] + place["y"]


def measure(browser: Browser, figures: dict[str, Any]) -> None:
    page = open_page(browser)
    renderer = page.evaluate(
        "()=>{const g=document.createElement('canvas').getContext('webgl');const e=g&&g.getExtension('WEBGL_debug_renderer_info');"
        "return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'unknown'}"
    )
    figures["renderer"] = renderer
    print("GPU renderer:", renderer)

    correlation = page.evaluate("""()=>{const salts=['u','t','r'];const rows=salts.map((s)=>Array.from({length:4000},(_,i)=>EBrainScene.hash(`memory:${i}-x`,s)));
      const corr=(a,b)=>{const m=(v)=>v.reduce((x,y)=>x+y,0)/v.length;const ma=m(a),mb=m(b);let n=0,da=0,db=0;
        a.forEach((v,i)=>{n+=(v-ma)*(b[i]-mb);da+=(v-ma)**2;db+=(b[i]-mb)**2});return Math.abs(n/Math.sqrt(da*db))};
      return Math.max(corr(rows[0],rows[1]),corr(rows[0],rows[2]),corr(rows[1],rows[2]))}""")
    check(
        figures, "HASH", correlation < 0.05, f"largest correlation between u, t and r over 4,000 ids {correlation:.4f}"
    )

    page.evaluate(DEFAULT_VIEW)
    page.wait_for_timeout(600)
    page.screenshot(path=str(DIST / "shot-universe.png"))
    shape = page.evaluate("""()=>{const s=proto.scene,H=document.getElementById('mesh').clientHeight;
      const pts=proto.view.nodes.map((n)=>s.screenPosition(n.id)).filter(Boolean);const xs=pts.map((p)=>p.x),ys=pts.map((p)=>p.y);
      const hubs=proto.view.clusters.filter((c)=>!c.parent_id).map((c)=>s.screenPosition(c.id));let m=1e9;
      for(let i=0;i<hubs.length;i++)for(let j=i+1;j<hubs.length;j++)m=Math.min(m,Math.hypot(hubs[i].x-hubs[j].x,hubs[i].y-hubs[j].y));
      return {H,hubs:hubs.length,nodes:proto.view.nodes.length,width:(Math.max(...xs)-Math.min(...xs))/H,height:(Math.max(...ys)-Math.min(...ys))/H,gap:m/H}}""")
    check(
        figures,
        "VA-2",
        shape["hubs"] >= 8 and 1150 <= shape["nodes"] <= 1200 and shape["gap"] >= 0.12,
        f"{shape['hubs']} clusters, {shape['nodes']} nodes, closest hubs {shape['gap']:.3f} H (stage {shape['H']} px)",
    )
    span = max(shape["width"], shape["height"])
    check(figures, "VA-7", 0.85 <= span <= 0.95, f"larger side of the node bounding box {span:.3f} H")

    page.evaluate("()=>{proto.scene.reset();proto.scene.setAutoRotate(true)}")
    page.mouse.move(2, 2)
    page.wait_for_timeout(900)
    turning = page.evaluate(SAMPLE, ["proto.scene.snapshot().yaw", 3000])
    rate = math.degrees(turning[-1][1] - turning[0][1]) / ((turning[-1][0] - turning[0][0]) / 1000)
    jumps = [math.degrees(b[1] - a[1]) for a, b in zip(turning, turning[1:], strict=False)]
    check(
        figures,
        "VA-8",
        3.5 <= abs(rate) <= 4.5 and max(map(abs, jumps)) < 0.45,
        f"{rate:.2f} deg/s, largest step between frames {max(map(abs, jumps)):.3f} deg",
    )

    page.evaluate(DEFAULT_VIEW)
    box = page.locator("#mesh").bounding_box()
    assert box
    left, top = box["x"] + 80, box["y"] + 320
    page.mouse.move(left, top)
    page.mouse.down()
    for step in range(1, 11):
        page.mouse.move(left + 15 * step, top)
    held = page.evaluate("()=>proto.scene.snapshot().yaw")
    page.mouse.up()
    coast = page.evaluate(SAMPLE, ["proto.scene.snapshot().yaw", 2000])
    moving = [b[0] for a, b in zip(coast, coast[1:], strict=False) if abs(b[1] - a[1]) > 1e-9]
    stopped = max(moving, default=0.0)
    check(
        figures,
        "VA-9",
        abs(held + 150 * 0.006) < 0.05 and stopped <= 1200,
        f"150 px drag turned {math.degrees(held):.1f} deg (expected -51.6); inertia stopped after {stopped:.0f} ms",
    )

    page.evaluate(DEFAULT_VIEW)
    page.wait_for_timeout(300)
    page.evaluate("()=>proto.scene.flyTo(proto.scene.worldPosition('source:codex'),2.4)")
    flight = page.evaluate(SAMPLE, ["proto.scene.snapshot().zoom", 1100])
    arrived = next(t for t, z in flight if abs(z - 2.4) < 1e-6)
    ratios = [b[1] / a[1] for a, b in zip(flight, flight[1:], strict=False)]
    check(
        figures,
        "VA-10",
        600 <= arrived <= 800 and min(ratios) >= 0.999 and max(ratios) < 1.08,
        f"fly-to took {arrived:.0f} ms, largest zoom step between frames {(max(ratios) - 1) * 100:.1f} %",
    )

    page.evaluate(DEFAULT_VIEW)
    page.wait_for_timeout(600)
    pair = page.evaluate(
        """()=>['source:codex','source:documents'].map((t)=>proto.view.nodes.find((n)=>n.cluster_id.startsWith(t+'|')).id)"""
    )
    hub_x, hub_y = point(page, "source:codex")
    expression = f"[proto.scene.alphaOf('{pair[0]}'),proto.scene.alphaOf('{pair[1]}')]"
    page.evaluate(
        "([e])=>{window.hoverRun=new Promise((done)=>{const read=new Function(`return (${e})`);const out=[];const start=performance.now();"
        "const step=(now)=>{out.push([now,read()]);if(now-start<900)requestAnimationFrame(step);else done(out)};requestAnimationFrame(step)})}",
        [expression],
    )
    page.mouse.move(hub_x, hub_y)
    hover = page.evaluate("()=>window.hoverRun")
    began = next(i for i, (_, v) in enumerate(hover) if abs(v[0] - hover[0][1][0]) > 1e-6)
    settled = next(t for t, v in hover[began:] if abs(v[0] - 1) < 1e-3 and abs(v[1] - 0.35) < 1e-3)
    took = settled - hover[began - 1][0]
    check(
        figures,
        "VA-11",
        120 <= took <= 240,
        f"hovered cluster {hover[0][1][0]:.2f} to {hover[-1][1][0]:.2f}, another {hover[0][1][1]:.2f} to "
        f"{hover[-1][1][1]:.2f}, in {took:.0f} ms",
    )
    page.screenshot(path=str(DIST / "shot-hover.png"))

    ids = "proto.view.nodes.slice(0,200).map((n)=>proto.scene.worldPosition(n.id))"
    page.mouse.move(2, 2)
    at_one = page.evaluate(f"()=>{ids}")
    page.evaluate("()=>proto.scene.flyTo(proto.scene.worldPosition('source:codex'),2.4)")
    page.wait_for_timeout(1000)
    page.screenshot(path=str(DIST / "shot-collections.png"))
    at_two = page.evaluate(f"()=>{ids}")
    level_two = page.evaluate("()=>proto.scene.snapshot().level")
    page.evaluate(
        "()=>{const c=proto.view.clusters.find((c)=>c.parent_id==='source:codex');proto.scene.flyTo(proto.scene.worldPosition(c.id),4.2)}"
    )
    page.wait_for_timeout(1000)
    page.screenshot(path=str(DIST / "shot-knowledge.png"))
    at_three = page.evaluate(f"()=>{ids}")
    level_three = page.evaluate("()=>proto.scene.snapshot().level")
    back = []
    for zoom in (1.7, 1.6, 3.0, 2.9):
        page.evaluate("(z)=>proto.scene.restore({zoom:z})", zoom)
        page.wait_for_timeout(120)
        back.append(page.evaluate("()=>proto.scene.snapshot().level"))
    check(
        figures,
        "VA-12",
        at_one == at_two == at_three and (level_two, level_three) == (2, 3) and back == [2, 1, 2, 2],
        f"200 positions unchanged across levels {level_two} and {level_three}; hysteresis at 1.7/1.6/3.0/2.9 gave {back}",
    )

    everything = "Object.fromEntries(proto.view.nodes.map((n)=>[n.id,proto.scene.worldPosition(n.id)]))"
    page.wait_for_timeout(500)
    first = page.evaluate(f"()=>{everything}")
    page.reload()
    page.wait_for_selector("body[data-state=ready]")
    page.wait_for_timeout(700)
    second = page.evaluate(f"()=>{everything}")
    check(figures, "VA-13", first == second, f"{len(first)} positions identical after reload: {first == second}")

    page.evaluate(DEFAULT_VIEW)
    page.wait_for_timeout(300)
    page.evaluate("""()=>{window.glide=new Promise((done)=>{const out=[];const start=performance.now();
      const step=(now)=>{if(window.proto.moved)out.push([now,proto.moved,proto.scene.worldPosition(proto.moved)]);
      if(now-start<1900)requestAnimationFrame(step);else done(out)};requestAnimationFrame(step)})}""")
    page.click("#second")
    glide = page.evaluate("()=>window.glide")
    goal = page.evaluate("()=>EBrainScene.layout(proto.view).nodes.get(proto.moved)")
    origin = first[glide[0][1]]
    whole = math.dist(origin, goal)
    off_line = max(math.dist(origin, p) + math.dist(p, goal) - whole for _, _, p in glide)
    ended = next(t for t, _, p in glide if math.dist(p, goal) < 1e-6) - glide[0][0]
    check(
        figures,
        "VA-14",
        glide[-1][2] == goal and off_line < 0.01 and 750 <= ended <= 1050,
        f"moved {whole:.0f} units on a straight line in about {ended:.0f} ms and ended exactly at its new position",
    )
    page.wait_for_timeout(400)
    page.screenshot(path=str(DIST / "shot-second-source.png"))
    page.context.close()


def speed(browser: Browser, figures: dict[str, Any]) -> None:
    results = {}
    for size in (100, 1168, 5000):
        page = open_page(browser, f"?nodes={size}")
        page.mouse.move(2, 2)
        page.wait_for_timeout(1500)
        frames = page.evaluate(SAMPLE, ["proto.scene.snapshot().yaw", 8000])
        gaps = [b[0] - a[0] for a, b in zip(frames, frames[1:], strict=False)]
        turned = abs(frames[-1][1] - frames[0][1]) > 0.2
        results[size] = {
            "median_fps": round(1000 / statistics.median(gaps), 1),
            "p95_ms": round(sorted(gaps)[int(0.95 * len(gaps))], 1),
            "max_ms": round(max(gaps), 1),
            "frames": len(gaps),
            "rotating": turned,
        }
        print(f"speed {size:>5} nodes: {results[size]}")
        page.context.close()
    figures["speed"] = results
    main, large = results[1168], results[5000]
    check(
        figures,
        "VA-15",
        main["median_fps"] >= 55
        and main["max_ms"] <= 50
        and large["median_fps"] >= 30
        and main["rotating"]
        and large["rotating"],
        f"1,168 nodes: median {main['median_fps']} fps, worst frame {main['max_ms']} ms; "
        f"5,000 nodes: median {large['median_fps']} fps",
    )


def palette(figures: dict[str, Any]) -> None:
    from PIL import Image

    picture = Image.open(DIST / "shot-universe.png").convert("RGB").crop((60, 120, 1220, 600))
    counted = picture.getcolors(maxcolors=1_000_000) or []
    coloured = sum(n for n, p in counted if max(p) - min(p) > 30) / (picture.width * picture.height)
    common = max(counted)[1]
    check(
        figures,
        "VA-1",
        common == (7, 8, 11) and coloured == 0,
        f"most common colour {common} (#07080b is (7, 8, 11)); share of coloured pixels {coloured:.5f}",
    )


def record(browser: Browser) -> None:
    with tempfile.TemporaryDirectory() as folder:
        page = open_page(browser, record_video_dir=folder, record_video_size=VIEWPORT)
        page.mouse.move(1250, 770)
        page.wait_for_timeout(6000)
        for hub in ("source:claude-code", "source:codex"):
            page.mouse.move(*point(page, hub), steps=25)
            page.wait_for_timeout(1900)
        box = page.locator("#mesh").bounding_box()
        assert box
        page.mouse.move(box["x"] + 200, box["y"] + 500, steps=15)
        page.mouse.down()
        for step in range(1, 41):
            page.mouse.move(box["x"] + 200 + 11 * step, box["y"] + 500 - 3 * step)
            page.wait_for_timeout(22)
        page.mouse.up()
        page.wait_for_timeout(1800)
        page.mouse.move(*point(page, "source:documents"), steps=20)
        page.wait_for_timeout(600)
        for _ in range(11):
            page.mouse.wheel(0, -90)
            page.wait_for_timeout(230)
        page.wait_for_timeout(2200)
        for _ in range(12):
            page.mouse.wheel(0, 130)
            page.wait_for_timeout(170)
        page.wait_for_timeout(1000)
        page.click("#reset")
        page.wait_for_timeout(1200)
        page.click("#second")
        page.wait_for_timeout(3500)
        video = page.video
        page.context.close()
        assert video
        shutil.copyfile(video.path(), DIST / "prototype.webm")


def main() -> int:
    if not PAGE.exists():
        print("Build the prototype first: python scripts/build_mesh_prototype.py")
        return 2
    figures: dict[str, Any] = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", args=GPU)
        measure(browser, figures)
        speed(browser, figures)
        palette(figures)
        if "--no-video" not in sys.argv:
            record(browser)
        browser.close()
    figures["problems"] = problems
    (DIST / "figures.json").write_text(json.dumps(figures, indent=2), encoding="utf-8")
    print("problems:", problems if problems else "none (no page error, no network request)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
