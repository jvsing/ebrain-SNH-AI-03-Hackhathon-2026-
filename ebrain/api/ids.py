"""Time-ordered identifiers (the UUID version 7 layout).

The engine breaks some ties by identifier, so identifiers must sort in the order they were made. They are
not capabilities: every read is scoped by row-level security.
"""

import secrets
import threading
import time
from uuid import UUID

_lock = threading.Lock()
_last = (0, 0)  # milliseconds, counter


def new_id() -> UUID:
    global _last
    with _lock:
        now = time.time_ns() // 1_000_000
        millis, counter = _last
        if now > millis:
            millis, counter = now, 0
        elif counter < 0xFFF:
            counter += 1
        else:
            millis, counter = millis + 1, 0
        _last = (millis, counter)
    return UUID(int=(millis << 80) | (0x7 << 76) | (counter << 64) | (0b10 << 62) | secrets.randbits(62))
