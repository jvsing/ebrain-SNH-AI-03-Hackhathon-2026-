// Controls of the visual prototype. Not part of the application.

(() => {
  const asked = Number(new URLSearchParams(window.location.search).get("nodes"));
  let view = EBrainSynthetic.generate(asked >= 20 && asked <= 20000 ? Math.floor(asked) : 1168);
  let steps = 0;
  let selected = null;

  const canvas = document.getElementById("mesh");
  const stage = document.getElementById("stage");
  const rotate = document.getElementById("rotate");
  const slider = document.getElementById("zoom");
  const percent = document.getElementById("percent");
  const path = document.getElementById("path");
  const note = document.getElementById("note");
  const size = () => ({ width: stage.clientWidth, height: Math.max(480, Math.min(720, window.innerHeight - 150)) });

  const scene = EBrainScene.create(canvas, size());
  scene.setGraph(view);
  rotate.checked = scene.autoRotateOn();

  // The slider is logarithmic from 80 % to 800 %.
  const toZoom = (position) => 0.8 * 10 ** (position / 1000);
  const toPosition = (zoom) => Math.round(1000 * Math.log10(zoom / 0.8));

  let lastShown = "";
  function sync() {
    const state = scene.snapshot();
    // Write to the page only when something changed.
    const shown = `${Math.round(state.zoom * 100)}%`;
    if (lastShown !== shown) {
      lastShown = shown;
      percent.textContent = shown;
      if (document.activeElement !== slider) slider.value = String(toPosition(state.zoom));
    }
    const here = scene.where();
    const label = (id) => view.clusters.find((c) => c.id === id)?.label;
    const text = ["Universe", label(here.top), label(here.collection)].filter(Boolean).join("  ›  ");
    if (path.textContent !== text) path.textContent = text;
    requestAnimationFrame(sync);
  }

  function select(id) {
    selected = id;
    if (!id) {
      scene.setHighlight([], [], false);
      note.textContent = "";
      return;
    }
    const near = view.edges.filter((e) => e.source === id || e.target === id);
    scene.setHighlight([id], near.map((e) => e.id), true);
    const node = view.nodes.find((n) => n.id === id);
    note.textContent = `Selected: ${node.subject ? `${node.subject} · ` : ""}${node.label}`;
  }

  scene.on("click", (hit) => {
    if (hit.type === "cluster") {
      scene.flyTo(scene.worldPosition(hit.id), hit.parentId ? 4.2 : 2.4);
    } else if (hit.level === 3) select(hit.id);
    else if (hit.level === 2) scene.flyTo(scene.worldPosition(hit.clusterId), 4.2);
    else scene.flyTo(scene.worldPosition(hit.topId), 2.4);
  });
  scene.on("background", () => select(null));

  rotate.addEventListener("change", () => scene.setAutoRotate(rotate.checked));
  slider.addEventListener("input", () => scene.zoomTo(toZoom(Number(slider.value))));
  document.getElementById("out").addEventListener("click", () => scene.zoomTo(scene.zoomTargetValue() / 1.25));
  document.getElementById("in").addEventListener("click", () => scene.zoomTo(scene.zoomTargetValue() * 1.25));
  document.getElementById("reset").addEventListener("click", () => {
    select(null);
    scene.reset();
  });
  document.getElementById("second").addEventListener("click", () => {
    const change = EBrainSynthetic.secondSource(view, steps);
    if (!change) return;
    steps += 1;
    view = change.view;
    scene.setGraph(view);
    select(change.moved);
    scene.reset();
    note.textContent = "A second source now supports one memory: it moves into Shared.";
    window.setTimeout(() => {
      if (selected === change.moved) select(null);
    }, 4000);
    window.proto.moved = change.moved;
    window.proto.view = view;
  });
  window.addEventListener("keydown", (event) => {
    const state = scene.snapshot();
    if (event.key === "Escape") {
      if (selected) select(null);
      else if (state.level === 3) scene.flyTo(scene.worldPosition(scene.where().top ?? "source:shared"), 2.4);
      else scene.reset();
    } else if (event.key === "ArrowLeft") scene.restore({ yaw: state.yaw + 0.08 });
    else if (event.key === "ArrowRight") scene.restore({ yaw: state.yaw - 0.08 });
    else if (event.key === "+" || event.key === "=") scene.zoomTo(scene.zoomTargetValue() * 1.25);
    else if (event.key === "-") scene.zoomTo(scene.zoomTargetValue() / 1.25);
    else return;
    event.preventDefault();
  });
  window.addEventListener("resize", () => {
    const next = size();
    scene.resize(next.width, next.height);
  });

  window.proto = { scene, view, moved: null };
  document.body.dataset.state = "ready";
  requestAnimationFrame(sync);
})();
