"""Navigation for a confirmed session. Nothing here runs before the session check in streamlit_app.py."""

from collections.abc import Callable
from functools import partial

import streamlit as st

from ebrain.contracts import views as v
from ebrain.web import logic
from ebrain.web.client import ApiClient
from ebrain.web.ui import (
    add,
    agents,
    ask,
    coming_soon,
    conflicts,
    evidence,
    history,
    home,
    mesh_page,
    notice_page,
    sources,
)
from ebrain.web.ui.common import Context

PAGES: tuple[tuple[str, str, Callable[[Context], None]], ...] = (
    ("home", "Home", home.render),
    ("ask", "Ask Memory", ask.render),
    ("add", "Add Memory", add.render),
    ("sources", "Sources and sessions", sources.render),
    ("conflicts", "Conflicts", conflicts.render),
    ("history", "History", history.render),
    ("evidence", "Evidence", evidence.render),
    ("mesh", "Memory Mesh", mesh_page.render),
    ("agents", "Agent setup", agents.render),
    ("coming-soon", "Coming soon", coming_soon.render),
)


def closed(render: Callable[[], None]) -> None:
    """One screen with no menu, for anyone who may not use the pages yet. It answers on every page address, and
    it clears a menu left on screen from before a sign-out."""
    screens = [st.Page(render, title="E-BRAIN", default=True)]
    screens += [st.Page(render, title=title, url_path=key) for key, title, _ in PAGES if key != "home"]
    st.navigation(screens, position="hidden").run()


def run(api: ApiClient, me: v.Me, landing: str = "home") -> None:
    if not me.notice_acknowledged:
        closed(partial(notice_page.render, api))
        return
    ctx = Context(api, me)
    for key, title, render in PAGES:
        ctx.pages[key] = st.Page(partial(render, ctx), title=title, url_path=key, default=key == landing)
    current = st.navigation(list(ctx.pages.values()), expanded=True)
    # Evidence links point at the root address (for example /?memory=<id>).
    if current.url_path == ctx.pages["home"].url_path and logic.has_target(st.query_params.to_dict()):
        params = st.query_params.to_dict()
        ctx.go("evidence", **{k: params[k] for k in logic.TARGET_KINDS if k in params})
    current.run()
