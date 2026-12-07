"""The local stdio MCP bridge for Claude Code and Codex (D-63)."""

from typing import Any
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel

from ebrain import __version__
from ebrain.cli import history
from ebrain.cli.connection import Connection
from ebrain.cli.errors import CliError, Unavailable
from ebrain.cli.storage import AGENTS
from ebrain.contracts import views as v
from ebrain.contracts.submission import CandidateClaim, SessionInput, Submission
from ebrain.mcp.tools import INSTRUCTIONS, ToolSession, derived_key, register_tools


class StdioBackend:
    def __init__(self, connection: Connection) -> None:
        self.connection = connection

    def context(self, project: str | None, limit: int) -> v.ContextPack:
        params: dict[str, str | int] = {"limit": limit}
        if project:
            params["project"] = project
        pack, _ = self.connection.call("GET", "/v1/context", v.ContextPack, params=params)
        return pack

    def ask(self, request: v.AskRequest) -> tuple[v.AskResult, str]:
        return self.connection.call("POST", "/v1/ask", v.AskResult, body=request)

    def evidence(self, snapshot_id: UUID) -> tuple[v.Snapshot, str]:
        return self.connection.call("GET", f"/v1/evidence/{snapshot_id}", v.Snapshot)

    def session(self, session: ToolSession) -> SessionInput:
        return SessionInput(agent_kind=AGENTS[self.connection.agent], **session.model_dump())

    def submit(self, submission: Submission) -> v.SubmissionResult:
        try:
            result, _ = self.connection.call("POST", "/v1/submissions", v.SubmissionResult, body=submission)
        except Unavailable as problem:
            raise Unavailable(f"{problem} Repeating the identical call is safe: it is stored once.") from None
        return result

    def next_part(self) -> dict[str, Any]:
        local = history.next_part(self.connection.store.home)
        if local.get("status") == "part":
            return local
        # Nothing approved on this computer is left: look for an import waiting on the server.
        try:
            found, _ = self.connection.call("POST", "/v1/imports/next-part", v.ImportNextPart)
        except CliError:
            return local  # a server without import
        if found.status == "nothing_pending":
            return local
        return found.model_dump(mode="json", exclude_defaults=True)

    def save_part(self, part_id: str, candidates: list[CandidateClaim], dry_run: bool) -> BaseModel:
        if part_id.startswith("srv:"):
            result, _ = self.connection.call(
                "POST",
                f"/v1/imports/parts/{UUID(part_id[4:])}/extraction",
                v.ImportExtractionResult,
                body=v.ImportExtraction(candidates=candidates, dry_run=dry_run),
            )
            return result
        home = self.connection.store.home
        submission = history.submission(home, part_id, candidates).model_copy(update={"dry_run": dry_run})
        saved = self.submit(submission.model_copy(update={"idempotency_key": derived_key(submission)}))
        if not saved.dry_run:
            history.saved(home, part_id)
        return saved

    def pending_note(self) -> str | None:
        try:
            found, _ = self.connection.call("GET", "/v1/imports/pending", v.ImportPending)
        except CliError:
            return None
        return found.note


def build_server(connection: Connection) -> MCPServer[Any]:
    server: MCPServer[Any] = MCPServer("ebrain", instructions=INSTRUCTIONS, version=__version__, log_level="WARNING")
    register_tools(server, StdioBackend(connection))
    return server


def serve(connection: Connection) -> None:
    build_server(connection).run("stdio")
