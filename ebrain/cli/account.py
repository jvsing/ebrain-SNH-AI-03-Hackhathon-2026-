"""login, logout and whoami."""

import time
import webbrowser
from collections.abc import Callable

from ebrain.auth.supabase import pkce_pair
from ebrain.contracts import views as v

from . import remote
from .connection import MARGIN, Connection, refresh
from .errors import CliError, LoginRequired, Unavailable, clean
from .loopback import PORT, TIMEOUT, Loopback
from .storage import Credential, CredentialStore

Say = Callable[[str], None]
ACKNOWLEDGE = 'Type "yes" to acknowledge this notice and start sign-in: '


def login(
    store: CredentialStore,
    agent: str,
    server: str,
    *,
    say: Say = print,
    ask: Callable[[str], str] = input,
    open_browser: Callable[[str], object] = webbrowser.open,
    timeout: float = TIMEOUT,
    port: int = PORT,
) -> None:
    """A new session for this one agent connection (D-62). The notice comes first (FR-006, BR-045)."""
    server = remote.normalize_server(server)
    store.path(agent)
    store.prepare()  # refuses an unsafe location before any session exists
    say(f"Contacting {server} (a sleeping free instance can take a minute) ...")
    config = remote.client_config(server)
    notice = remote.notice(server)
    say("\n" + clean(notice.text) + f"\n\nNotice version: {clean(notice.version)}\n")
    try:
        answer = ask(ACKNOWLEDGE)
    except EOFError:
        answer = ""
    if answer.strip().lower() != "yes":
        raise CliError("The notice was not acknowledged. Sign-in was not started and nothing was stored.")

    verifier, challenge = pkce_pair()  # the verifier stays in this process
    auth = remote.AuthServer(config.supabase_url, config.publishable_key)
    with Loopback(lambda redirect: auth.authorize_url(redirect, challenge), port=port) as listener:
        say("Opening your default browser for GitHub sign-in. If nothing opens, open this local address once:")
        say(f"  {listener.start_url}")
        try:
            open_browser(listener.start_url)
        except (webbrowser.Error, OSError):
            pass  # the address is on screen
        code = listener.wait(timeout)
    try:
        session = auth.exchange(code, verifier)
    except remote.SessionEnded:
        raise CliError("The sign-in service refused the sign-in. Nothing was stored. Try again.") from None

    try:
        me = _acknowledge(server, agent, session.access_token, notice.version)
        credential = Credential(
            agent=agent,
            server=server,
            supabase_url=config.supabase_url,
            publishable_key=config.publishable_key,
            access_token=session.access_token,
            refresh_token=session.refresh_token,
            expires_at=session.expires_at,
            github_login=me.github_login,
        )
        with store.locked(agent):
            previous = _previous(store, agent)
            store.save(credential)
    except BaseException:
        _discard(auth, session.access_token)  # a session that will not be stored is not left behind
        raise
    if previous is not None:
        _end_replaced(previous, say)
    say(f"Signed in as {clean(me.github_login)} for {agent}. Session stored under {store.home}")


def _acknowledge(server: str, agent: str, token: str, version: str) -> v.Me:
    response = remote.send(
        server,
        "POST",
        "/api/v1/me/notice",
        headers={"Authorization": f"Bearer {token}"},
        json=v.AcknowledgeNotice(version=version).model_dump(),
    )
    if response.status_code != 200:
        refusal = remote.api_error(response, agent, server)
        raise CliError(f"Sign-in was not completed and nothing was stored. {refusal}")
    me = remote.parse(response, v.Me)
    if not me.notice_acknowledged:
        raise CliError("The server did not record the acknowledgment. Nothing was stored.")
    return me


def _previous(store: CredentialStore, agent: str) -> Credential | None:
    try:
        return store.load(agent)
    except CliError:
        return None  # unreadable: the new session replaces it


def _discard(auth: remote.AuthServer, token: str) -> None:
    try:
        auth.sign_out(token)
    except CliError:
        pass


def _end_replaced(credential: Credential, say: Say) -> None:
    auth = remote.AuthServer(credential.supabase_url, credential.publishable_key)
    try:
        token = credential.access_token
        if credential.expires_at - MARGIN <= time.time():
            token = auth.refresh(credential.refresh_token).access_token
        ended = auth.sign_out(token)
    except remote.SessionEnded:
        ended = True
    except CliError:
        ended = False
    if not ended:
        say("Note: the previous session of this agent connection could not be confirmed as ended.")


def logout(store: CredentialStore, agent: str, *, force: bool = False, say: Say = print) -> None:
    """Ends the session at the authentication server, then removes it here."""
    with store.locked(agent):
        try:
            credential = store.load(agent)
        except CliError:
            store.delete(agent)
            say(
                f"The stored session for {agent} could not be read. It was removed here, but it was NOT ended at "
                "the sign-in service."
            )
            return
        if credential is None:
            say(f"Not signed in for {agent}. Nothing to do.")
            return
        try:
            ended = _end(store, credential)
        except Unavailable:
            ended = False
        if not ended and not force:
            raise CliError(
                "The sign-out could not be confirmed, so the session is kept here. Try again, or add --force to "
                "remove it from this computer only."
            )
        store.delete(agent)
    if ended:
        say(f"Signed out {agent}: the session is ended and removed from this computer.")
    else:
        say(f"Removed the {agent} session from this computer. It was NOT confirmed as ended at the sign-in service.")


def _end(store: CredentialStore, credential: Credential) -> bool:
    """True when the server no longer honours this session. The caller holds the lock."""
    auth = remote.AuthServer(credential.supabase_url, credential.publishable_key)
    try:
        if credential.expires_at - MARGIN <= time.time():
            credential = refresh(store, credential)
        if auth.sign_out(credential.access_token):
            return True
        return auth.sign_out(refresh(store, credential).access_token)
    except LoginRequired:
        return True  # it cannot be refreshed: already ended


def whoami(store: CredentialStore, agents: list[str], *, say: Say = print) -> bool:
    """Asks the server, so a revoked or signed-out session is reported as such. True if all asked are good."""
    good = True
    for agent in agents:
        try:
            if store.load(agent) is None:
                say(f"{agent}: not signed in")
                good = False
                continue
            me, server = Connection(store, agent).call("GET", "/v1/me", v.Me)
        except CliError as problem:
            say(f"{agent}: {problem}")
            good = False
            continue
        workspace = "notice acknowledged" if me.notice_acknowledged else "the notice must be acknowledged: log in again"
        say(f"{agent}: {clean(me.github_login)} at {server} ({workspace})")
        good = good and me.notice_acknowledged
    return good
