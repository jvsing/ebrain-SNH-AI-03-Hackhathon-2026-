"""Import operations. They exist only when EBRAIN_IMPORT is on; every one acts on the caller's own workspace."""

import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Request

from ebrain.auth.supabase import Principal
from ebrain.contracts import views
from ebrain.db.access import Database, Workspace
from ebrain.imports import extraction, github, save, staging, store
from ebrain.imports.guard import StorageGuard
from ebrain.runtime import Runtime

from . import notice
from .errors import ApiError

REPOSITORY_LABEL = "Public GitHub repository"


def register(
    api: FastAPI,
    runtime: Runtime,
    database: Database,
    principal: Callable[..., Principal],
    guard: StorageGuard,
    fingerprint_key: Callable[[], bytes],
) -> None:
    settings = runtime.settings
    Caller = Annotated[Principal, Depends(principal)]
    # One server process: this bounds the heavy work happening at the same moment (EC-64).
    slots = threading.BoundedSemaphore(settings.import_concurrency)

    def own(caller: Principal, *, write: bool = True) -> AbstractContextManager[Workspace]:
        return database.workspace(caller, notice.NOTICE_VERSION, write=write)

    @contextmanager
    def slot() -> Iterator[None]:
        if not slots.acquire(blocking=False):
            raise ApiError(429, "IMPORTS_BUSY", "E-BRAIN is busy with other imports. Try again in a few minutes.")
        try:
            yield
        finally:
            slots.release()

    def room(ws: Workspace) -> None:
        if guard.state(ws.db) != "ok":
            raise ApiError(
                503,
                "IMPORTS_PAUSED",
                "Imports are paused for a while because shared storage is almost full. "
                "Your agents can still save and read memory. Try again later.",
            )

    def purge() -> None:
        store.purge_expired(database)

    def one(ws: Workspace, job: store.Job) -> views.ImportJobView:
        return staging.view(ws, job)

    @api.get("/v1/imports", operation_id="listImports")
    def list_imports(caller: Caller) -> views.ImportList:
        purge()
        with own(caller) as ws:
            store.expire(ws)
            memories, used = store.memories_and_bytes(ws)
            return views.ImportList(
                items=[one(ws, job) for job in store.jobs(ws)],
                paused=guard.state(ws.db) != "ok",
                has_connection=store.has_connection(ws),
                budget=views.ImportBudget(
                    memories_used=memories,
                    memories_limit=settings.budget_memories,
                    bytes_used=used,
                    bytes_limit=settings.budget_evidence_bytes,
                ),
            )

    @api.post("/v1/imports", operation_id="createImport")
    def create_import(caller: Caller, body: views.ImportCreate) -> views.ImportJobView:
        purge()
        with own(caller) as ws:
            room(ws)
            return one(ws, staging.create(ws, body, settings))

    @api.get("/v1/imports/pending", operation_id="getPendingImport")
    def pending(caller: Caller) -> views.ImportPending:
        with own(caller, write=False) as ws:
            return views.ImportPending(note=extraction.pending_note(ws))

    @api.post("/v1/imports/next-part", operation_id="nextImportPart")
    def next_part(request: Request, caller: Caller) -> views.ImportNextPart:
        if "authorization" not in request.headers:
            raise ApiError(401, "UNAUTHENTICATED", "This operation is for a connected agent.")
        with own(caller) as ws:
            return extraction.next_part(ws, f"stdio:{caller.session_id}")

    @api.post("/v1/imports/parts/{part_id}/extraction", operation_id="saveImportExtraction")
    def save_extraction(
        request: Request, caller: Caller, part_id: UUID, body: views.ImportExtraction
    ) -> views.ImportExtractionResult:
        if "authorization" not in request.headers:
            raise ApiError(401, "UNAUTHENTICATED", "This operation is for a connected agent.")
        with own(caller) as ws:
            guard.require_writable(ws.db)
            return extraction.save(
                ws, f"srv:{part_id}", f"stdio:{caller.session_id}", "Local agent", body.candidates, body.dry_run
            )

    @api.post("/v1/imports/{import_id}/parts", operation_id="addImportParts")
    def add_parts(caller: Caller, import_id: UUID, body: views.ImportParts) -> views.ImportJobView:
        with slot(), own(caller) as ws:
            room(ws)
            if staging.required(ws, import_id).kind == "GITHUB":
                raise ApiError(409, "IMPORT_STATE", "A repository import takes no uploaded text.")
            return one(ws, staging.add(ws, import_id, body.parts, settings))

    @api.post("/v1/imports/{import_id}/github", operation_id="stageRepository")
    def stage_repository(caller: Caller, import_id: UUID, body: views.ImportRepository) -> views.ImportJobView:
        with slot():
            with own(caller) as ws:
                room(ws)
                job = staging.required(ws, import_id, "STAGING")
                if job.kind != "GITHUB":
                    raise ApiError(409, "IMPORT_STATE", "This import is not a repository import.")
            try:
                found = github.fetch(body.repository, caller.github_login)  # no database lock while GitHub is slow
            except github.GitHubRefused as refused:
                with own(caller) as ws:
                    store.update_job(ws, import_id, status="FAILED", reason=refused.code)
                raise ApiError(refused.status, refused.code, refused.message) from None
            with own(caller) as ws:
                for start in range(0, len(found.parts), 20):
                    staging.add(ws, import_id, found.parts[start : start + 20], settings)
                job = staging.required(ws, import_id, "STAGING")
                store.update_job(ws, import_id, counts=dict(job.counts) | {"skipped_files": found.skipped})
                return one(ws, staging.finish(ws, import_id))

    @api.post("/v1/imports/{import_id}/ready", operation_id="finishImportStaging")
    def finish(caller: Caller, import_id: UUID) -> views.ImportJobView:
        with own(caller) as ws:
            return one(ws, staging.finish(ws, import_id))

    @api.post("/v1/imports/{import_id}/preview", operation_id="previewImport")
    def preview(caller: Caller, import_id: UUID, body: views.ImportSelection) -> views.ImportPreview:
        with slot(), own(caller, write=False) as ws:
            return save.preview(ws, import_id, set(body.excluded), body.page, fingerprint_key(), settings)

    @api.post("/v1/imports/{import_id}/save", operation_id="saveImport")
    def commit(caller: Caller, import_id: UUID, body: views.ImportSelection) -> views.ImportJobView:
        with slot(), own(caller) as ws:
            room(ws)
            return one(ws, save.commit(ws, import_id, set(body.excluded), fingerprint_key(), settings))

    @api.post("/v1/imports/{import_id}/discard", operation_id="discardImport")
    def discard(caller: Caller, import_id: UUID) -> views.ImportJobView:
        with own(caller) as ws:
            return one(ws, staging.discard(ws, import_id))

    @api.post("/v1/imports/{import_id}/undo", operation_id="undoImport")
    def undo(caller: Caller, import_id: UUID) -> views.ImportJobView:
        with own(caller) as ws:
            return one(ws, save.undo(ws, import_id, fingerprint_key()))
