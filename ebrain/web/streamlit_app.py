"""Web entry point: notice, GitHub sign-in and the live-session check. Pages run only after that check."""

import html

import streamlit as st

from ebrain.auth.browser import HANDOFF_COOKIE, START_PATH
from ebrain.auth.supabase import AuthUnavailable
from ebrain.runtime import runtime
from ebrain.web import logic
from ebrain.web.client import ApiClient, Kind
from ebrain.web.ui import home, loading, shell
from ebrain.web.ui.common import ENDED, NOT_ELIGIBLE, NoticeLevel, notice, plain, reset_user_state

NOTICE = """**Pilot notice.** This pilot ends **26 Dec 2026, 08:00 IST** and its data is deleted on
**9 Jan 2027, 08:00 IST**. Signing in with GitHub creates an account record at our authentication provider
(Supabase). Do not store secrets or other people's personal data."""

MESSAGES = {
    "failed": "Sign-in failed. Start again from this page.",
    "unavailable": "Sign-in is unavailable right now. Retry.",
    "not-eligible": NOT_ELIGIBLE,
}

st.set_page_config(page_title="E-BRAIN", page_icon="◈", layout="centered")
rt = runtime()
API = f"http://127.0.0.1:{rt.settings.port}/api"

token = rt.signin.take_handoff(st.context.cookies.get(HANDOFF_COOKIE))
if token:
    reset_user_state()
    st.session_state["token"] = token
    st.session_state.pop("flash", None)

# Every run asks the API, which asks the authentication server, before anything of the user's is drawn.
me = None
ended: tuple[NoticeLevel, str] | None = None
if "token" in st.session_state:
    with loading.bar("Checking session", total=2) as progress:
        loading.tick("Asking the authentication server")
        answer = ApiClient(API, st.session_state["token"]).me()
        if answer.ok:
            me = answer.value
            progress.step("Session confirmed")
        elif answer.kind is Kind.SIGNED_OUT:
            reset_user_state()
            ended = ("warning", ENDED)
        elif answer.kind is Kind.NOT_ELIGIBLE:
            reset_user_state()
            ended = ("error", NOT_ELIGIBLE)
        else:
            st.title("◈ E-BRAIN")
            notice("error", "Your session could not be confirmed. Nothing is shown until it can be.")
            st.button("Retry")
            st.stop()


def signed_out() -> None:
    st.title("◈ E-BRAIN")
    st.caption("Private pilot: a personal memory with evidence.")
    if flash := st.session_state.get("flash"):
        notice("info", flash)  # fixed texts of this package only
    if ended:
        notice(*ended)
    st.markdown(NOTICE)
    outcome = st.query_params.get("signin")
    if outcome in MESSAGES:
        notice("error", MESSAGES[outcome])
    target = logic.target_from(st.query_params.to_dict())
    start = START_PATH
    if target:
        start = f"{START_PATH}?{target.kind}={target.id}"
        notice(
            "info",
            "This link opens a stored record, and only for its owner. Signing in below returns to it. If it does "
            "not, paste the line below on the **Evidence** page.",
        )
        st.code(f"?{target.kind}={target.id}", language=None)
    if rt.auth is None:
        notice("warning", "Sign-in is not configured on this deployment yet.")
    else:
        st.markdown(
            f'<a id="signin" href="{html.escape(start)}" target="_self">Sign in with GitHub</a>',
            unsafe_allow_html=True,
        )
    with st.expander("System status"):
        home.system_status(ApiClient(API))


if me is None:
    shell.closed(signed_out)
else:
    api = ApiClient(API, st.session_state["token"])
    shell.run(api, me)
    # Account controls are rendered after navigation so they sit at the bottom of the sidebar.
    with st.sidebar:
        plain(f"Signed in as {me.github_login}")
        check, out = st.columns(2)
        check.button("Check session again", help="Asks the authentication server whether this session is still active.")
        if out.button("Sign out"):
            old = st.session_state["token"]
            reset_user_state()  # the token and everything shown with it go first
            try:
                rt.auth.sign_out(old)  # type: ignore[union-attr]
                after = ApiClient(API, old).me()
                st.session_state["flash"] = (
                    "Signed out. The old session is now refused (HTTP 401)."
                    if after.status == 401
                    else f"Signed out here, but the old session answered HTTP {after.status}. Report this."
                )
            except AuthUnavailable:
                st.session_state["flash"] = (
                    "Signed out of this page. The sign-out could not be confirmed with the server."
                )
            st.query_params.clear()
            st.rerun()
