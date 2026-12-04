"""Deterministic text normalization for subjects, predicates, values, scopes and slots."""

import json
import re
import unicodedata
from collections.abc import Iterable, Mapping

_ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿­"))
_SEPARATORS = re.compile(r"[\s_\-./\\:]+")
_NAME_NOISE = re.compile(r"[^\w +#]")
_VERSION = re.compile(r"(?:([a-z]+)[\s\-_]?)?(\d+(?:\.\d+)+)")
_WORD = re.compile(r"[\w+#@%]+(?:[.\-'][\w+#@%]+)*")

_SCOPE_KEYS = {"env": "environment", "repo": "repository", "org": "organization"}
_ENVIRONMENTS = {"prod": "production", "stg": "staging", "stage": "staging", "dev": "development"}

Scope = tuple[tuple[str, str], ...]


def text(value: str) -> str:
    folded = unicodedata.normalize("NFKC", value).translate(_ZERO_WIDTH).casefold()
    return " ".join(folded.split())


def name(value: str) -> str:
    """Subject, alias, predicate and project key: 'Server-A', 'server_a' and 'server a' are one."""
    cleaned = _NAME_NOISE.sub("", _SEPARATORS.sub(" ", text(value)))
    cleaned = " ".join(cleaned.split()).removeprefix("the ")
    return cleaned or text(value)


def value(raw: str, predicate: str = "") -> str:
    """Comparison form of a value. A version prefix that only repeats the predicate is dropped."""
    cleaned = text(raw).strip(" .;,!\"'`") or text(raw)
    match = _VERSION.fullmatch(cleaned)
    if match:
        prefix = match.group(1)
        tokens = name(predicate).split()
        if (
            prefix is None
            or prefix in ("v", "version")
            or any(len(prefix) > 1 and t.startswith(prefix) for t in tokens)
        ):
            return match.group(2)
    return cleaned


def scope(pairs: Mapping[str, str] | Iterable[tuple[str, str]]) -> Scope:
    items = pairs.items() if isinstance(pairs, Mapping) else pairs
    result: dict[str, str] = {}
    for raw_key, raw_value in items:
        key = name(raw_key)
        key = _SCOPE_KEYS.get(key, key)
        item = value(raw_value)
        if key == "environment":
            item = _ENVIRONMENTS.get(item, item)
        result[key] = item
    return tuple(sorted(result.items()))


def slot_key(project: str, subject: str, predicate: str, normalized_scope: Scope) -> str:
    """One slot per project label, subject, predicate and scope. Different slots coexist (BR-011)."""
    return json.dumps([name(project), subject, predicate, normalized_scope], separators=(",", ":"), ensure_ascii=False)


def words(raw: str) -> list[str]:
    return _WORD.findall(text(raw))
