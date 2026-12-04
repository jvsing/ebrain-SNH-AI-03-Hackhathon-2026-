"""Build the isolated Mesh V2 visual prototype as one self-contained HTML file (synthetic data only).

The page makes no network request: its content security policy forbids every source but its own text.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTOTYPE = ROOT / "prototypes" / "mesh-v2"
SCENE_JS = ROOT / "ebrain" / "web" / "mesh" / "frontend" / "scene.js"
SCRIPTS = (SCENE_JS, PROTOTYPE / "synthetic.js", PROTOTYPE / "bootstrap.js")
OUTPUT = PROTOTYPE / "dist" / "mesh-prototype.html"

STYLE = """
html,body{margin:0;background:#0d0e11;color:#e6e8ec;font:13px system-ui,'Segoe UI',sans-serif}
main{max-width:1240px;margin:0 auto;padding:10px 14px}
header{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}
h1{font-size:15px;margin:0 0 6px}
.banner{border:1px dashed #8b9099;padding:3px 10px;letter-spacing:1px;font-size:11px;margin-bottom:6px}
#stage{position:relative;border:1px solid #1d1f24;border-radius:8px;overflow:hidden;background:#07080b}
#mesh{display:block;outline:none}
#path{position:absolute;top:10px;right:14px;color:#8b9099;font-size:12px;pointer-events:none}
.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:9px 0}
button{background:#15171b;color:#e6e8ec;border:1px solid #2b2e35;border-radius:16px;padding:6px 13px;cursor:pointer}
button:hover{border-color:#5a5e66}
button:disabled{color:#6b7078;cursor:default}
input[type=range]{flex:1;min-width:160px;accent-color:#eff2f9}
input[type=checkbox]{accent-color:#eff2f9}
#note{color:#8b9099;min-height:18px}
"""

BODY = """
<main>
<header><h1>E-BRAIN · Memory Mesh V2 prototype</h1>
<div class="banner">SYNTHETIC PROTOTYPE DATA — NOT YOUR MEMORY</div></header>
<div id="stage"><canvas id="mesh" tabindex="0" aria-label="Memory Mesh prototype"></canvas><div id="path"></div></div>
<div class="controls">
<label><input type="checkbox" id="rotate"> Auto-rotate</label>
<button type="button" id="out" aria-label="Zoom out">−</button>
<input type="range" id="zoom" min="0" max="1000" aria-label="Zoom">
<button type="button" id="in" aria-label="Zoom in">+</button>
<span id="percent">100%</span>
<button type="button" id="reset">Reset</button>
<button type="button" id="second">Add a second source</button>
<button type="button" disabled>🔒 Structured Knowledge Map (2D) · Coming Soon</button>
</div>
<div id="note" aria-live="polite"></div>
</main>
"""


def build() -> Path:
    scripts = []
    for path in SCRIPTS:
        text = path.read_text(encoding="utf-8")
        if "</script" in text.lower():
            raise ValueError(f"{path.name} would end its script element early")
        scripts.append(f"<script>\n{text}\n</script>")
    policy = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'"
    page = (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{policy}">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>Memory Mesh V2 prototype (synthetic)</title><style>{STYLE}</style></head>\n"
        f"<body>{BODY}{''.join(scripts)}</body></html>\n"
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8", newline="\n")
    return OUTPUT


if __name__ == "__main__":
    print(build())
