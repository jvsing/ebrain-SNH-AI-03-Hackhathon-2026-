const POINTS = [[18, 22], [60, 12], [122, 18], [146, 54], [124, 92], [60, 100], [16, 78]];

export default function GraphArt() {
  return <svg className="graph-art" width="160" height="110" viewBox="0 0 160 110" aria-hidden="true" focusable="false">
    <g stroke="currentColor" strokeWidth="1.25" opacity="0.6">
      {POINTS.map(([x, y]) => <line key={x} x1="80" y1="55" x2={x} y2={y} />)}
      <line x1="18" y1="22" x2="60" y2="12" />
      <line x1="122" y1="18" x2="146" y2="54" />
    </g>
    <g fill="currentColor">
      <circle cx="80" cy="55" r="8" />
      {POINTS.map(([x, y]) => <circle key={x} cx={x} cy={y} r="5" />)}
    </g>
  </svg>;
}
