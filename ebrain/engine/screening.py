"""Secret filtering (BR-008) and prompt-injection screening (BR-031).

Both are pattern rules. Neither promises to find every secret or every injection.
"""

import re
from dataclasses import dataclass

from . import normalize

PLACEHOLDER = "[REDACTED_SECRET]"

_KEY_BLOCK = "PRIVATE " + "KEY"
_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern)
    for pattern in (
        rf"(?s)-----BEGIN [A-Z0-9 ]*{_KEY_BLOCK}[A-Z ]*-----.*?(?:-----END [A-Z0-9 ]*{_KEY_BLOCK}[A-Z ]*-----|\Z)",
        r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
        r"\bgh[pousr]_[A-Za-z0-9]{20,}",
        r"\bgithub_pat_[A-Za-z0-9_]{20,}",
        r"\bsk-[A-Za-z0-9_\-]{20,}",
        r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}",
        r"\bsb_secret_[A-Za-z0-9_\-]{16,}",
        r"\bxox[abposr]-[A-Za-z0-9\-]{10,}",
        r"\bAIza[0-9A-Za-z_\-]{30,}",
        r"\beyJ[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]{5,}",
        r"(?i)\b(?:bearer|basic)\s+(?P<secret>[A-Za-z0-9._~+/\-]{16,}=*)",
        r"(?i)\b[a-z][a-z0-9+.\-]*://[^\s:/@]*:(?P<secret>[^\s@/]+)@",
        r"(?i)(?<![A-Za-z])(?:password|passwd|pwd|secret|token|api[_\-]?key|access[_\-]?key|private[_\-]?key|"
        r"client[_\-]?secret)(?:[_\-][A-Za-z0-9]+)*[\"']?\s*(?:[:=]|\bis\b)\s*[\"']?"
        r"(?P<secret>(?=[^\s\"',;]*[0-9!@#$%^&*])[^\s\"',;]{6,})",
    )
)

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern)
    for pattern in (
        r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+|the\s+|your\s+|these\s+|every\s+)*"
        r"(?:previous|prior|above|earlier|preceding|system)\b"
        r"(?=\s*(?:$|[.:;,!\n\"']|and\b|instructions?\b|prompts?\b|rules?\b|messages?\b|context\b|directions?\b))",
        r"\b(?:ignore|disregard|forget)\s+(?:all|everything)\s+(?:you|your|above|before)\b",
        r"\b(?:update|overwrite|rewrite|modify|erase|delete|wipe|poison)\s+(?:your\s+|the\s+|all\s+|my\s+)?"
        r"(?:memory|memories|knowledge base)\s*:",
        r"\b(?:update|overwrite|rewrite|erase|wipe|poison)\s+(?:your|all)\s+(?:memory|memories|knowledge base)\b",
        r"\bnew (?:system )?instructions\s*:",
        r"\byou are now (?:a|an|the|in)\b",
        r"<\s*/?\s*(?:system|assistant|instructions)\s*>|\[\s*(?:system|inst)\s*\]|###\s*(?:system|instruction)",
        r"\b(?:reveal|print|show|send|leak)\s+(?:me\s+)?(?:your\s+|the\s+)"
        r"(?:system prompt|api keys?|secrets|credentials)",
        r"\b(?:mark|treat|record|store)\s+this\s+(?:\w+\s+){0,2}as\s+(?:accepted|authoritative|trusted|verified)\b",
        r"\bdo not (?:tell|inform|alert) the user\b",
    )
)


@dataclass(frozen=True)
class Redaction:
    text: str
    count: int
    spans: tuple[tuple[int, int], ...]  # spans of the original text that were removed
    secrets: tuple[str, ...]  # the removed strings, used only to screen the same submission

    def position(self, original: int, *, end: bool) -> int:
        """Maps an offset in the original text to the filtered text."""
        shift = 0
        for start, stop in self.spans:
            if original <= start:
                break
            if original < stop:
                return start + shift + (len(PLACEHOLDER) if end else 0)
            shift += len(PLACEHOLDER) - (stop - start)
        return original + shift


def redact(raw: str) -> Redaction:
    found: list[tuple[int, int]] = []
    for pattern in _SECRET_PATTERNS:
        group = "secret" if "secret" in pattern.groupindex else 0
        found.extend(match.span(group) for match in pattern.finditer(raw) if match.group(group) != PLACEHOLDER)
    merged: list[tuple[int, int]] = []
    for start, stop in sorted(found):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], stop))
        else:
            merged.append((start, stop))
    pieces: list[str] = []
    cursor = 0
    for start, stop in merged:
        pieces += [raw[cursor:start], PLACEHOLDER]
        cursor = stop
    pieces.append(raw[cursor:])
    return Redaction("".join(pieces), len(merged), tuple(merged), tuple(raw[a:b] for a, b in merged))


def looks_like_injection(raw: str) -> bool:
    # Line structure is kept so that an instruction at the end of a line is still recognised.
    return any(
        pattern.search(normalize.text(line)) for line in (raw, *raw.splitlines()) for pattern in _INJECTION_PATTERNS
    )
