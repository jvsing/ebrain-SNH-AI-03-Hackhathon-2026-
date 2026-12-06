import { Pause, Play } from "lucide-react";
import { useEffect, useRef, useState } from "react";

const WIDTH = 240;
const HEIGHT = 160;
const SCALE = 2;
const MOTION_QUERY = "(prefers-reduced-motion: reduce)";
const TURN_PER_MS = (2 * Math.PI) / 22000;
const NODES = [
  [0, 0, 0, 6.4],
  [-67, -23, 18, 3.8], [-28, -49, 33, 3.5], [31, -45, 22, 4.2],
  [66, -9, 23, 4.8], [45, 37, 34, 3.5], [-5, 48, 20, 4.2],
  [-57, 26, 35, 4.4], [-48, -26, -40, 3.6], [4, -49, -45, 4.4],
  [56, -18, -40, 3.7], [56, 22, -35, 4.5], [8, 45, -40, 3.8],
  [-47, 28, -39, 3.5],
] as const;
const EDGES = [
  [0,1], [0,2], [0,3], [0,4], [0,5], [0,6], [0,7], [0,9], [0,11], [0,13],
  [1,2], [2,3], [3,4], [4,5], [5,6], [6,7], [7,1],
  [8,9], [9,10], [10,11], [11,12], [12,13], [13,8],
  [1,8], [3,10], [5,11], [6,12], [7,13],
] as const;

function drawGraph(context: CanvasRenderingContext2D, angle: number) {
  const sin = Math.sin(angle);
  const cos = Math.cos(angle);
  const tilt = 0.32 + 0.12 * Math.sin(angle);
  const points = NODES.map(([x, y, z, radius]) => {
    const side = x * cos - z * sin;
    const rotatedDepth = x * sin + z * cos;
    const vertical = y * Math.cos(tilt) - rotatedDepth * Math.sin(tilt);
    const depth = y * Math.sin(tilt) + rotatedDepth * Math.cos(tilt);
    const perspective = 234 / (234 - depth);
    return { x: WIDTH / 2 + side * perspective, y: HEIGHT / 2 + vertical * perspective,
      radius: radius * perspective, depth: (depth + 85) / 170 };
  });
  context.clearRect(0, 0, WIDTH, HEIGHT);
  context.lineWidth = 0.9;
  for (const [from, to] of EDGES) {
    const a = points[from];
    const b = points[to];
    context.strokeStyle = `rgb(255 255 255 / ${0.12 + (a.depth + b.depth) * 0.22})`;
    context.beginPath();
    context.moveTo(a.x, a.y);
    context.lineTo(b.x, b.y);
    context.stroke();
  }
  const hub = points[0];
  const halo = context.createRadialGradient(hub.x, hub.y, 0, hub.x, hub.y, 20);
  halo.addColorStop(0, "rgb(255 255 255 / 25%)");
  halo.addColorStop(1, "rgb(255 255 255 / 0%)");
  context.fillStyle = halo;
  context.fillRect(hub.x - 20, hub.y - 20, 40, 40);
  for (const point of points.sort((a, b) => a.depth - b.depth)) {
    context.fillStyle = `rgb(255 255 255 / ${point === hub ? 1 : 0.38 + point.depth * 0.54})`;
    context.beginPath();
    context.arc(point.x, point.y, point.radius, 0, 2 * Math.PI);
    context.fill();
  }
}

export default function KnowledgeGraph() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const angle = useRef(0.72);
  const [rotating, setRotating] = useState(() => !window.matchMedia(MOTION_QUERY).matches);

  useEffect(() => {
    const preference = window.matchMedia(MOTION_QUERY);
    const onChange = (event: MediaQueryListEvent) => { if (event.matches) setRotating(false); };
    preference.addEventListener("change", onChange);
    return () => preference.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    const context = canvas.current?.getContext("2d");
    if (!context) return;
    context.setTransform(SCALE, 0, 0, SCALE, 0, 0);
    drawGraph(context, angle.current);
    if (!rotating) return;

    let previous: number | undefined;
    let frame: number;
    const animate = (now: number) => {
      angle.current = (angle.current + Math.min(40, now - (previous ?? now)) * TURN_PER_MS) % (2 * Math.PI);
      previous = now;
      drawGraph(context, angle.current);
      frame = requestAnimationFrame(animate);
    };
    frame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frame);
  }, [rotating]);

  return <div className="knowledge-visual">
    <canvas ref={canvas} width={WIDTH * SCALE} height={HEIGHT * SCALE} aria-hidden="true" />
    <button type="button" className="graph-motion" aria-label={rotating ? "Pause graph rotation" : "Start graph rotation"}
      onClick={() => setRotating((running) => !running)}>
      {rotating ? <Pause size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
    </button>
  </div>;
}
