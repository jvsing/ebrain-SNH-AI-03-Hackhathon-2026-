"""Browser consent for the OAuth client, using the current E-BRAIN web session."""

from html import escape
from urllib.parse import urlsplit

from anyio import to_thread
from mcp.server.auth.provider import construct_redirect_uri
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route

from ebrain.api.errors import ApiError
from ebrain.api.notice import NOTICE_VERSION
from ebrain.auth.supabase import AuthUnavailable, NotEligible, Principal, Unauthenticated
from ebrain.auth.web_session import CONSENT_REQUEST, HEADERS, START_PATH, CsrfRejected, Session, WebSessions
from ebrain.db import connections
from ebrain.db.access import NoticeRequired
from ebrain.remote.oauth import SCOPES, OAuthProvider, Pending

PAGE_HEADERS = {
    **HEADERS,
    "Referrer-Policy": "same-origin",
    "X-Frame-Options": "DENY",
}


def _page(content: str, status: int = 200, *, redirect: str = "") -> HTMLResponse:
    target = urlsplit(redirect)
    allow_redirect = f" {target.scheme}://{target.netloc}" if target.netloc else ""
    headers = PAGE_HEADERS | {
        "Content-Security-Policy": (
            f"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'{allow_redirect}"
        )
    }
    return HTMLResponse(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Connect to E-BRAIN</title><style>"
        ":root{color-scheme:light dark}body{font:1rem/1.55 system-ui,sans-serif;margin:0;padding:2rem}"
        "main{max-width:34rem;margin:8vh auto;padding:2rem;border:1px solid gray;border-radius:1rem}"
        "button{font:inherit;padding:.45rem 1rem;margin:.75rem .5rem 0 0;cursor:pointer}"
        f"</style></head><body><main><h1>Connect to E-BRAIN</h1>{content}</main></body></html>",
        status_code=status,
        headers=headers,
    )


def _expired() -> Response:
    return _page("<p>This request expired. Start the connection again in your tool.</p>", 400)


def _issue(provider: OAuthProvider, principal: Principal, pending: Pending, session: Session) -> str:
    params = pending.params
    with provider.database.workspace(principal, NOTICE_VERSION) as ws:
        provider.guard.require_writable(ws.db)
        return connections.issue_code(
            ws,
            pending.client_id,
            provider.resource,
            params.scopes or SCOPES,
            params.code_challenge,
            str(params.redirect_uri),
            params.redirect_uri_provided_explicitly,
            session.binding,
        )


def consent_route(provider: OAuthProvider, sessions: WebSessions) -> Route:
    def notice() -> Response:
        return _page(
            f'<p>Open E-BRAIN and accept the pilot notice first.</p><p><a href="{sessions.base}/">Open E-BRAIN</a></p>',
            409,
        )

    async def consent(request: Request) -> Response:
        post = request.method == "POST"
        query_id = request.query_params.get("req", "")
        if not CONSENT_REQUEST.fullmatch(query_id):
            return _expired()
        pending = provider.pending(query_id)
        if pending is None:
            return _expired()
        form = await request.form() if post else None
        if form is not None and form.getlist("req") != [query_id]:
            return _page("<p>Open the consent page in your tool again.</p>", 400)
        try:
            principal, session = await to_thread.run_sync(
                lambda: sessions.authenticate(
                    request, form_csrf=str(form.get("csrf", "")) if form is not None else None
                )
            )
        except Unauthenticated:
            if post:
                return _page("<p>Sign in again and restart the connection in your tool.</p>", 401)
            return RedirectResponse(f"{START_PATH}?consent={query_id}", status_code=303, headers=PAGE_HEADERS)
        except CsrfRejected:
            return _page("<p>The request could not be confirmed. Open the consent page again.</p>", 403)
        except NotEligible:
            return _page("<p>This account cannot use the pilot. Sign in with an eligible account.</p>", 403)
        except AuthUnavailable:
            return _page("<p>Sign-in is temporarily unavailable. Try again shortly.</p>", 503)

        if not provider.allows(principal.user_id):
            return _page(
                "<p>Remote connections are not open to this account yet.</p>"
                "<p>Claude Code and Codex can still connect: choose them on the E-BRAIN Connect page.</p>",
                403,
            )

        if form is None:
            identity = await to_thread.run_sync(provider.database.identity, principal)
            if identity.notice_version != NOTICE_VERSION or identity.workspace_id is None:
                return notice()
            label = escape(pending.label)
            login = escape(principal.github_login)
            return _page(
                f"<p><strong>{label}</strong> wants to read and save your E-BRAIN memory. "
                f"You are signed in to E-BRAIN as <strong>{login}</strong>. "
                f"Only allow it if you added E-BRAIN in {label} yourself just now.</p>"
                f'<form method="post" action="/oauth/consent?req={query_id}">'
                f'<input type="hidden" name="req" value="{query_id}">'
                f'<input type="hidden" name="csrf" value="{escape(session.csrf)}">'
                '<button type="submit" name="decision" value="allow">Allow</button>'
                '<button type="submit" name="decision" value="cancel">Cancel</button></form>',
                redirect=str(pending.params.redirect_uri),
            )

        decision = form.get("decision")
        if decision not in ("allow", "cancel"):
            return _page("<p>Choose Allow or Cancel on the consent page.</p>", 400)
        pending = provider.pending(query_id, consume=True)
        if pending is None:
            return _expired()
        params = pending.params
        redirect = str(params.redirect_uri)
        if decision == "cancel":
            location = construct_redirect_uri(redirect, error="access_denied", state=params.state)
        else:
            try:
                code = await to_thread.run_sync(_issue, provider, principal, pending, session)
            except NoticeRequired:
                return notice()
            except connections.InvalidCredential:
                return _expired()
            except ApiError:
                return _page("<p>E-BRAIN storage is full. Try connecting again later.</p>", 503)
            location = construct_redirect_uri(redirect, code=code, state=params.state)
        return RedirectResponse(location, status_code=303, headers=PAGE_HEADERS)

    return Route("/oauth/consent", consent, methods=["GET", "POST"])
