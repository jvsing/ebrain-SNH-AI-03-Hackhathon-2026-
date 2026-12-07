"""Shared database size guard for memory writes and later import staging."""

import logging
import threading
import time
from typing import Literal

from ebrain.api.errors import ApiError
from ebrain.db.access import Connection
from ebrain.settings import Settings

StorageState = Literal["ok", "paused", "warning", "full"]
log = logging.getLogger(__name__)


class StorageGuard:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._next_check = 0.0
        self._next_warning = 0.0
        self._state: StorageState = "ok"

    def state(self, db: Connection) -> StorageState:
        with self._lock:
            now = time.monotonic()
            if now < self._next_check:
                return self._state
            row = db.execute("select pg_database_size(current_database())").fetchone()
            assert row is not None
            percent = 100 * int(row[0]) / self.settings.db_limit_bytes
            if percent >= self.settings.guard_full_pct:
                self._state = "full"
            elif percent >= self.settings.guard_warn_pct:
                self._state = "warning"
            elif percent >= self.settings.guard_pause_pct:
                self._state = "paused"
            else:
                self._state = "ok"
            if self._state in ("warning", "full") and now >= self._next_warning:
                log.warning("storage_warning percent=%d", percent)
                self._next_warning = now + 3600
            self._next_check = now + 60
            return self._state

    def require_writable(self, db: Connection) -> None:
        if self.state(db) == "full":
            raise ApiError(503, "STORAGE_FULL", "Storage is full. Reading still works. Try saving again later.")
