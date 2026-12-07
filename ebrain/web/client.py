"""The web's only way to reach memory: the HTTP contract, with the caller's bearer token.

Every call returns an Outcome. A response is shown only if it validates against the contract model; anything
else is a named failure, never partial data. Nothing here retries: a write is sent at most once per call.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, ValidationError

from ebrain.contracts import views as v
from ebrain.contracts.graph import GraphPayload
from ebrain.contracts.submission import Submission
from ebrain.contracts.vocabulary import ClaimStatus

TIMEOUT = 20.0
Params = dict[str, str | int | bool | list[str]]


class Kind(StrEnum):
    OK = "OK"
    SIGNED_OUT = "SIGNED_OUT"  # 401
    NOT_ELIGIBLE = "NOT_ELIGIBLE"  # 403
    NOT_AVAILABLE = "NOT_AVAILABLE"  # the server has no such operation (yet)
    NOT_FOUND = "NOT_FOUND"  # unknown, foreign or forgotten: indistinguishable on purpose (BR-043)
    NOTICE_REQUIRED = "NOTICE_REQUIRED"
    STALE = "STALE"  # 409 REVISION_CONFLICT
    CONFLICT = "CONFLICT"
    INVALID = "INVALID"
    BUSY = "BUSY"
    UNAVAILABLE = "UNAVAILABLE"
    FAILED = "FAILED"
    BAD_RESPONSE = "BAD_RESPONSE"
    NOT_SENT = "NOT_SENT"  # no connection: the server never received it
    NO_ANSWER = "NO_ANSWER"  # sent, or possibly sent, and nothing came back


@dataclass(frozen=True)
class Outcome[T]:
    kind: Kind
    value: T | None = None
    status: int = 0
    code: str | None = None
    request_id: str | None = None
    write: bool = False

    @property
    def ok(self) -> bool:
        return self.kind is Kind.OK and self.value is not None

    @property
    def uncertain_write(self) -> bool:
        """A write whose effect is unknown. It must be checked, not blindly repeated."""
        return self.write and self.kind in {Kind.NO_ANSWER, Kind.FAILED, Kind.BAD_RESPONSE}


def default_http() -> httpx.Client:
    """The API is on the loopback of the same process (D-64): no proxy from the environment ever sees the token."""
    return httpx.Client(timeout=TIMEOUT, trust_env=False)


def _problem(response: httpx.Response) -> v.Problem | None:
    try:
        return v.Problem.model_validate_json(response.content)
    except ValidationError:
        return None


def classify(status: int, problem: v.Problem | None) -> Kind:
    code = problem.code if problem else None
    if status == 401:
        return Kind.SIGNED_OUT
    if status == 403:
        return Kind.NOT_ELIGIBLE
    if status == 404:
        # A missing record is a contract Problem; the framework's bare 404 means the operation does not exist.
        return Kind.NOT_FOUND if problem else Kind.NOT_AVAILABLE
    if status in {405, 501}:
        return Kind.NOT_AVAILABLE
    if status == 409:
        if code == "NOTICE_ACKNOWLEDGMENT_REQUIRED":
            return Kind.NOTICE_REQUIRED
        return Kind.STALE if code == "REVISION_CONFLICT" else Kind.CONFLICT
    if status == 422:
        return Kind.INVALID
    if status == 429:
        return Kind.BUSY
    if status == 503:
        return Kind.UNAVAILABLE
    return Kind.FAILED


class ApiClient:
    def __init__(self, base: str, token: str | None = None) -> None:
        self.base = base.rstrip("/")
        self._token = token

    def __repr__(self) -> str:  # the token never appears in a representation
        return f"ApiClient({self.base!r})"

    def _call[M: BaseModel](
        self,
        method: str,
        path: str,
        model: type[M],
        *,
        params: Mapping[str, str | int | bool | list[str]] | None = None,
        body: BaseModel | None = None,
        write: bool = False,
        also_ok: tuple[int, ...] = (),
    ) -> Outcome[M]:
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            with default_http() as http:
                response = http.request(
                    method,
                    self.base + path,
                    headers=headers,
                    params=dict(params) if params else None,
                    json=body.model_dump(mode="json") if body is not None else None,
                )
        except (httpx.ConnectError, httpx.ConnectTimeout):
            return Outcome(Kind.NOT_SENT, write=write)
        except httpx.HTTPError:
            return Outcome(Kind.NO_ANSWER, write=write)
        status = response.status_code
        if status == 200 or status in also_ok:
            try:
                value = model.model_validate_json(response.content)
            except ValidationError:
                if status == 200:
                    return Outcome(Kind.BAD_RESPONSE, status=status, write=write)
            else:
                return Outcome(Kind.OK, value, status=status, write=write)
        problem = _problem(response)
        return Outcome(
            classify(status, problem),
            status=status,
            code=problem.code if problem else None,
            request_id=problem.request_id if problem else None,
            write=write,
        )

    # system and identity
    def ready(self) -> Outcome[v.Readiness]:
        return self._call("GET", "/ready", v.Readiness, also_ok=(503,))

    def me(self) -> Outcome[v.Me]:
        return self._call("GET", "/v1/me", v.Me)

    def notice(self) -> Outcome[v.NoticeView]:
        return self._call("GET", "/v1/notice", v.NoticeView)

    def acknowledge_notice(self, version: str) -> Outcome[v.Me]:
        return self._call("POST", "/v1/me/notice", v.Me, body=v.AcknowledgeNotice(version=version), write=True)

    # memory
    def submit(self, submission: Submission) -> Outcome[v.SubmissionResult]:
        return self._call("POST", "/v1/submissions", v.SubmissionResult, body=submission, write=not submission.dry_run)

    def memories(
        self,
        *,
        q: str | None = None,
        project: str | None = None,
        status: ClaimStatus | None = None,
        valid_at: datetime | None = None,
        known_at: datetime | None = None,
        limit: int = 100,
    ) -> Outcome[v.MemoryList]:
        params: dict[str, str | int | bool] = {"limit": limit}
        if q:
            params["q"] = q
        if project:
            params["project"] = project
        if status:
            params["status"] = status.value
        if valid_at:
            params["valid_at"] = valid_at.isoformat()
        if known_at:
            params["known_at"] = known_at.isoformat()
        return self._call("GET", "/v1/memories", v.MemoryList, params=params)

    def memory(self, memory_id: UUID) -> Outcome[v.MemoryDetail]:
        return self._call("GET", f"/v1/memories/{memory_id}", v.MemoryDetail)

    def ask(self, request: v.AskRequest) -> Outcome[v.AskResult]:
        return self._call("POST", "/v1/ask", v.AskResult, body=request)

    def evidence(self, snapshot_id: UUID) -> Outcome[v.Snapshot]:
        return self._call("GET", f"/v1/evidence/{snapshot_id}", v.Snapshot, params={"agent_labels": True})

    def conflicts(self, project: str | None = None) -> Outcome[v.ConflictList]:
        return self._call("GET", "/v1/conflicts", v.ConflictList, params={"project": project} if project else None)

    # sources and forget
    def sessions(self, project: str | None = None, limit: int = 100) -> Outcome[v.SessionList]:
        params: dict[str, str | int | bool] = {"limit": limit}
        if project:
            params["project"] = project
        return self._call("GET", "/v1/sessions", v.SessionList, params=params)

    def session(self, session_id: UUID) -> Outcome[v.SessionDetail]:
        return self._call("GET", f"/v1/sessions/{session_id}", v.SessionDetail)

    def forget_preview(self, request: v.ForgetRequest) -> Outcome[v.ForgetPreview]:
        return self._call("POST", "/v1/forget/preview", v.ForgetPreview, body=request)

    def forget_confirm(self, request: v.ForgetConfirm) -> Outcome[v.ForgetReceipt]:
        return self._call("POST", "/v1/forget/confirm", v.ForgetReceipt, body=request, write=True)

    # mesh and demonstration data
    def graph(
        self,
        project: str | None = None,
        include_evidence: bool = False,
        grouping: Literal["project", "source"] = "project",
        limit: int | None = None,
        pins: Sequence[UUID] = (),
    ) -> Outcome[GraphPayload]:
        params: Params = {"include_evidence": include_evidence, "grouping": grouping}
        if project:
            params["project"] = project
        if limit is not None:
            params["limit"] = limit
        if pins:
            params["pin"] = [str(pin) for pin in pins]  # sent as repeated parameters
        return self._call("GET", "/v1/graph", GraphPayload, params=params)

    def load_demo(self) -> Outcome[v.DemoLoadResult]:
        return self._call("POST", "/v1/demo/load", v.DemoLoadResult, write=True)
