"""One agent connection: its stored session, kept fresh, used for API calls."""

import time
from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel

from . import remote
from .errors import LoginRequired
from .storage import Credential, CredentialStore

MARGIN = 60  # seconds: refresh a token that is about to expire


class Connection:
    def __init__(self, store: CredentialStore, agent: str) -> None:
        self.store = store
        self.agent = agent
        store.path(agent)  # validates the name

    def _stored(self) -> Credential:
        credential = self.store.load(self.agent)
        if credential is None:
            raise LoginRequired(
                f"Not signed in for {self.agent}. Log in again: ebrain login --server <your E-BRAIN address> "
                f"--agent {self.agent}"
            )
        return credential

    def credential(self, refused: str | None = None) -> Credential:
        """A session with a usable access token. `refused` is a token the API just rejected.

        Refreshing happens under the lock and starts by reading again: if another process already rotated
        the session, its result is used and the spent refresh token is not sent twice.
        """

        def usable(found: Credential) -> bool:
            return found.access_token != refused and found.expires_at - time.time() > MARGIN

        found = self._stored()
        if usable(found):
            return found
        with self.store.locked(self.agent):
            found = self._stored()
            if usable(found):
                return found
            return refresh(self.store, found)

    def call[M: BaseModel](
        self,
        method: str,
        path: str,
        model: type[M],
        *,
        params: Mapping[str, str | int] | None = None,
        body: BaseModel | None = None,
    ) -> tuple[M, str]:
        """The validated answer and the server it came from.

        A 401 is refused before anything happens on the server, so one retry with a refreshed token is safe
        for writes too.
        """
        payload: Any = body.model_dump(mode="json") if body is not None else None
        credential = self.credential()
        for attempt in (1, 2):
            response = remote.send(
                credential.server,
                method,
                "/api" + path,
                headers={"Authorization": f"Bearer {credential.access_token}"},
                params=params,
                json=payload,
            )
            if response.status_code != 401 or attempt == 2:
                break
            credential = self.credential(refused=credential.access_token)
        if response.status_code != 200:
            raise remote.api_error(response, self.agent, credential.server)
        return remote.parse(response, model), credential.server


def refresh(store: CredentialStore, credential: Credential) -> Credential:
    """Rotates and persists at once. The caller holds the lock."""
    try:
        session = remote.AuthServer(credential.supabase_url, credential.publishable_key).refresh(
            credential.refresh_token
        )
    except remote.SessionEnded:
        raise LoginRequired(remote.session_ended(credential.agent, credential.server)) from None
    rotated = credential.model_copy(
        update={
            "access_token": session.access_token,
            "refresh_token": session.refresh_token,
            "expires_at": session.expires_at,
        }
    )
    store.save(rotated)
    return rotated
