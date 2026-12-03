"""Walking-skeleton web page (S00): notice, GitHub sign-in, live-session check, honest status."""

import html

import httpx
import streamlit as st

from ebrain.auth.browser import HANDOFF_COOKIE, START_PATH
from ebrain.auth.supabase import AuthUnavailable
from ebrain.runtime import runtime

NOTICE = """**Pilot notice.** This pilot ends **26 Dec 2026, 08:00 IST** and its data is deleted on
**9 Jan 2027, 08:00 IST**. Signing in with GitHub creates an account record at our authentication provider
(Supabase). Do not store secrets or other people's personal data."""

MESSAGES = {
    "failed": "Sign-in failed. Start again from this page.",
    "unavailable": "Sign-in is unavailable right now. Retry.",
    "not-eligible": "This account cannot use the pilot. It needs exactly one verified GitHub identity.",
}

st.set_page_config(page_title="E-BRAIN", page_icon="◈", layout="centered")
rt = runtime()
API = f"http://127.0.0.1:{rt.settings.port}/api"


def call(path: str, token: str | None = None) -> tuple[int, dict]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = httpx.get(API + path, headers=headers, timeout=20)
        return response.status_code, response.json()
    except (httpx.HTTPError, ValueError):
        return 0, {}


token = rt.signin.take_handoff(st.context.cookies.get(HANDOFF_COOKIE))
if token:
    st.session_state["token"] = token
    st.session_state.pop("flash", None)

st.title("◈ E-BRAIN")
st.caption("Walking skeleton. Memory features are not available yet.")

if flash := st.session_state.get("flash"):
    st.info(flash)

me = None
if "token" in st.session_state:
    status, body = call("/v1/me", st.session_state["token"])
    if status == 200:
        me = body
    elif status == 401:
        st.session_state.pop("token")
        st.warning("Your session is no longer active. Sign in again.")
    elif status == 403:
        st.session_state.pop("token")
        st.error(MESSAGES["not-eligible"])
    else:
        st.error("Your session could not be confirmed. Nothing is shown until it can be.")
        st.button("Retry")
        st.stop()

if me is None:
    st.markdown(NOTICE)
    outcome = st.query_params.get("signin")
    if outcome in MESSAGES:
        st.error(MESSAGES[outcome])
    if rt.auth is None:
        st.warning("Sign-in is not configured on this deployment yet.")
    else:
        st.markdown(
            f'<a id="signin" href="{html.escape(START_PATH)}" target="_self">Sign in with GitHub</a>',
            unsafe_allow_html=True,
        )
else:
    st.success(f"Signed in as {me['github_login']}")
    st.code(f"account {me['user_id']}")
    left, right = st.columns(2)
    left.button("Check session again", help="Asks the authentication server whether this session is still active.")
    if right.button("Sign out"):
        old = st.session_state.pop("token")
        try:
            rt.auth.sign_out(old)  # type: ignore[union-attr]
            status, _ = call("/v1/me", old)
            st.session_state["flash"] = (
                "Signed out. The old session is now refused (HTTP 401)."
                if status == 401
                else f"Signed out here, but the old session answered HTTP {status}. Report this."
            )
        except AuthUnavailable:
            st.session_state["flash"] = "Signed out of this page. The sign-out could not be confirmed with the server."
        st.rerun()

with st.expander("System status"):
    status, body = call("/ready")
    if status == 0:
        st.write("The API did not answer.")
    else:
        st.write(f"Sign-in: **{body.get('sign_in')}** · Database: **{body.get('database')}**")
