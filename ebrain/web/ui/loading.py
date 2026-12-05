"""Monochrome determinate loading bar for slow Streamlit reruns.

Progress is counted in *real completed steps* (API reads and writes), never in simulated elapsed time. The bar is
our own `st.html` markup: no Streamlit internals, no third-party request, no new dependency. Stored text never
reaches it — messages are package-authored strings.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from html import escape
from typing import Any

import streamlit as st

_current: ContextVar["Progress | None"] = ContextVar("ebrain_loading_progress", default=None)


def dark_theme() -> bool:
    """The theme the browser is actually showing. It may follow the person's system, not the configured base."""
    shown = st.context.theme.type
    return shown == "dark" if shown else st.get_option("theme.base") == "dark"


def _markup(percent: int, message: str, dark: bool) -> str:
    """A small centred bar on a full-screen canvas. Replacing the holder is the only thing that reveals the page."""
    canvas = "#000000" if dark else "#FFFFFF"
    track = "#101010" if dark else "#F7F7F7"
    border = "#292929" if dark else "#E5E5E5"
    fill = "#FFFFFF" if dark else "#000000"
    inside = "#000000" if dark else "#FFFFFF"
    muted = "#A3A3A3" if dark else "#666666"
    safe = escape(message)
    return (
        f'<div style="position:fixed;inset:0;z-index:2147483647;background:{canvas};'
        f'display:flex;align-items:center;justify-content:center">'
        f'<div style="width:240px;text-align:center">'
        f'<div role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{percent}" '
        f'aria-label="{safe}" style="height:22px;background:{track};border:1px solid {border};'
        f'border-radius:6px;overflow:hidden">'
        f'<div style="height:100%;min-width:40px;width:{percent}%;background:{fill};color:{inside};'
        f"font-size:10px;font-weight:600;display:flex;align-items:center;justify-content:center;"
        f'transition:width 160ms ease">{percent}%</div></div>'
        f'<div style="margin-top:12px;color:{muted};font-size:11px">{safe}</div>'
        f"</div></div>"
    )


@dataclass
class Progress:
    holder: Any
    total: int
    label: str
    steps: int = 0

    def step(self, message: str | None = None) -> None:
        """One real operation finished — advance and redraw."""
        self.steps = min(self.steps + 1, self.total)
        self._render(message or self.label)

    def finish(self) -> None:
        self.steps = self.total
        self._render("Ready")
        self.holder.empty()  # the bar exists only while something is loading

    def _render(self, message: str) -> None:
        percent = int(100 * self.steps / self.total)
        self.holder.html(_markup(percent, message, dark_theme()))


@contextmanager
def bar(label: str = "Loading", total: int = 6) -> Iterator[Progress]:
    """Show a bar for one script run. Always clears, including on stop/switch-page exits."""
    holder = st.empty()
    progress = Progress(holder=holder, total=max(total, 1), label=label)
    progress._render(label)
    token = _current.set(progress)
    try:
        yield progress
    finally:
        _current.reset(token)
        progress.finish()


def tick(message: str | None = None) -> None:
    """Advance the active bar after a real operation. A no-op when no bar is active (e.g. the Mesh page)."""
    progress = _current.get()
    if progress is not None:
        progress.step(message)
