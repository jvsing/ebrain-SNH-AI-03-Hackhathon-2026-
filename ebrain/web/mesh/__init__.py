"""3D Memory Mesh (S06, SCR-024): `render_mesh(payload)` draws the graph payload inside a Streamlit page.

`take_event()` hands the page what the browser asked for since the last run.
"""

from .component import MeshEvent, render_mesh, take_event

__all__ = ["MeshEvent", "render_mesh", "take_event"]
