"""Keyed fingerprints that stop forgotten content from returning (BR-020).

Every fingerprint is an HMAC under a key held outside the database. A SEGMENT fingerprint is prefixed with
one byte holding its word count, so an identical phrase is found inside differently wrapped text. Paraphrased,
translated or transformed content is not detected, and Forget previews say so.
"""

import hashlib
import hmac
import re
from collections.abc import Iterable

from ebrain.contracts.engine import ExclusionRecord

from . import normalize

SESSION, ORIGIN, CONTENT, SEGMENT = "SESSION", "ORIGIN", "CONTENT", "SEGMENT"
_MAX_WORDS = 255
_BREAKS = re.compile(r"(?<=[.!?])\s+|[\n\r;]+")


def content_hash(content: str) -> str:
    return hashlib.sha256(" ".join(normalize.words(content)).encode()).hexdigest()


def _mac(key: bytes, kind: str, item: str) -> bytes:
    if not key:
        raise ValueError("a fingerprint key is required")
    return hmac.new(key, f"{kind}\x00{item}".encode(), hashlib.sha256).digest()


def session(key: bytes, agent_kind: str, external_session_id: str) -> bytes:
    return _mac(key, SESSION, f"{agent_kind}\x00{external_session_id}")


def origin(key: bytes, origin_ref: str) -> bytes:
    return _mac(key, ORIGIN, normalize.text(origin_ref))


def content(key: bytes, raw: str) -> bytes:
    return _mac(key, CONTENT, " ".join(normalize.words(raw)))


def segment(key: bytes, phrase_words: list[str]) -> bytes:
    kept = phrase_words[:_MAX_WORDS]
    return bytes([len(kept)]) + _mac(key, SEGMENT, " ".join(kept))


def _distinctive(phrase_words: list[str], minimum_words: int, minimum_chars: int) -> bool:
    return len(phrase_words) >= minimum_words or len(" ".join(phrase_words)) >= minimum_chars


def segments_of(contents: Iterable[str], excerpts: Iterable[str], values: Iterable[str]) -> list[list[str]]:
    """Phrases of forgotten records that are distinctive enough to block on their own."""
    phrases: dict[str, list[str]] = {}
    sources = [(piece, 5, 24) for item in contents for piece in _BREAKS.split(item)]
    sources += [(item, 4, 20) for item in excerpts]
    sources += [(item, 3, 12) for item in values]
    for raw, minimum_words, minimum_chars in sources:
        found = normalize.words(raw)
        if found and _distinctive(found, minimum_words, minimum_chars):
            phrases.setdefault(" ".join(found), found)
    return list(phrases.values())


class Matcher:
    """Answers only match or no match."""

    def __init__(self, records: Iterable[ExclusionRecord], key: bytes) -> None:
        self.key = key
        self.known = {(record.kind, bytes(record.fingerprint)) for record in records}
        self.lengths = sorted({fp[0] for kind, fp in self.known if kind == SEGMENT and fp})

    def session(self, agent_kind: str, external_session_id: str) -> bool:
        return bool(self.known) and (SESSION, session(self.key, agent_kind, external_session_id)) in self.known

    def origin(self, origin_ref: str | None) -> bool:
        return bool(self.known) and origin_ref is not None and (ORIGIN, origin(self.key, origin_ref)) in self.known

    def text(self, raw: str) -> bool:
        if not self.known:
            return False
        if (CONTENT, content(self.key, raw)) in self.known:
            return True
        found = normalize.words(raw)
        return any(
            (SEGMENT, segment(self.key, found[start : start + length])) in self.known
            for length in self.lengths
            for start in range(len(found) - length + 1)
        )
