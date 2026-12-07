"""Run remote tools directly against the authenticated grant's workspace."""

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError

from ebrain.api import service
from ebrain.api.errors import ApiError
from ebrain.api.notice import NOTICE_VERSION
from ebrain.contracts import views as v
from ebrain.contracts.submission import CandidateClaim, SessionInput, Submission
from ebrain.contracts.vocabulary import AgentKind
from ebrain.db import connections, store
from ebrain.db.access import Database, DatabaseUnavailable, NoticeRequired, Workspace
from ebrain.imports import extraction
from ebrain.imports.guard import StorageGuard
from ebrain.mcp.tools import ToolSession
from ebrain.remote.oauth import GrantAccessToken
from ebrain.settings import Settings


def _credentials() -> GrantAccessToken:
    token = get_access_token()
    if not isinstance(token, GrantAccessToken):
        raise ToolError("Connect this tool to E-BRAIN again.")
    return token


class RemoteBackend:
    def __init__(self, database: Database, guard: StorageGuard, settings: Settings) -> None:
        self.database = database
        self.guard = guard
        self.settings = settings

    @contextmanager
    def _workspace(self, *, write: bool = False, save: bool = False) -> Iterator[Workspace]:
        token = _credentials()
        grant = token.grant
        try:
            with self.database.workspace(grant.principal, NOTICE_VERSION, write=write) as ws:
                # Serialize calls with Disconnect and re-check after obtaining the lock.
                live = connections.active_grant(ws.db, grant.id, lock=True)
                if live is None or live.workspace_id != ws.workspace_id or token.resource is None:
                    raise ToolError("This connection ended. Connect to E-BRAIN again.")
                if connections.token_row(ws.db, connections.digest(token.token), "ACCESS", token.resource) is None:
                    raise ToolError("This connection ended. Connect to E-BRAIN again.")
                if save or write:
                    self.guard.require_writable(ws.db)
                yield ws
                if self.guard.state(ws.db) != "full":
                    connections.touch(ws, grant.id, wrote=write)
        except NoticeRequired:
            raise ToolError("Open E-BRAIN and accept the current pilot notice first.") from None
        except DatabaseUnavailable:
            raise ToolError("Storage is unavailable. Retry. Repeating an identical submission is safe.") from None
        except ApiError as error:
            message = f"{error.code}: {error.title}" if error.code == "STORAGE_FULL" else error.title
            raise ToolError(message) from None

    def context(self, project: str | None, limit: int) -> v.ContextPack:
        with self._workspace() as ws:
            return service.context_pack(store.load_state(ws), project, limit)

    def ask(self, request: v.AskRequest) -> tuple[v.AskResult, str]:
        with self._workspace(save=True) as ws:
            return service.ask(ws, request), self.settings.app_url

    def evidence(self, snapshot_id: UUID) -> tuple[v.Snapshot, str]:
        with self._workspace() as ws:
            return service.snapshot(ws, snapshot_id), self.settings.app_url

    def session(self, session: ToolSession) -> SessionInput:
        grant = _credentials().grant
        external = f"mcp:{grant.id.hex[:8]}:{grant.id.hex[8:]}:{session.external_session_id}"
        if len(external) > 200:
            external = f"mcp:{grant.id.hex[:8]}:{grant.id.hex[8:]}:{hashlib.sha256(external.encode()).hexdigest()}"
        return SessionInput(
            agent_kind=AgentKind.MCP,
            agent_label=grant.label,
            **(session.model_dump() | {"external_session_id": external}),
        )

    def submit(self, submission: Submission) -> v.SubmissionResult:
        key = self.settings.fingerprint_key
        if not key:
            raise ToolError("Submission is unavailable. Ask the E-BRAIN owner to check configuration.")
        grant_id = _credentials().grant.id
        namespaced = hashlib.sha256(f"{grant_id}:{submission.idempotency_key}".encode()).hexdigest()
        submission = submission.model_copy(update={"idempotency_key": "remote-" + namespaced})
        with self._workspace(write=not submission.dry_run) as ws:
            return service.submit(ws, submission, key).result

    def next_part(self) -> dict[str, Any]:
        grant = _credentials().grant
        with self._workspace() as ws:
            if not self.settings.import_enabled:
                return {"status": "nothing_pending"}
            return extraction.next_part(ws, str(grant.id)).model_dump(mode="json", exclude_defaults=True)

    def save_part(self, part_id: str, candidates: list[CandidateClaim], dry_run: bool) -> v.ImportExtractionResult:
        grant = _credentials().grant
        # Staging an extraction is not a memory write: nothing is saved until the user presses Save.
        with self._workspace(save=not dry_run) as ws:
            if not self.settings.import_enabled or not part_id.startswith(extraction.PREFIX):
                raise ToolError("There is no import part available. Open E-BRAIN to check your imports.")
            return extraction.save(ws, part_id, str(grant.id), grant.label, candidates, dry_run)

    def pending_note(self) -> str | None:
        if not self.settings.import_enabled:
            return None
        with self._workspace() as ws:
            return extraction.pending_note(ws)
