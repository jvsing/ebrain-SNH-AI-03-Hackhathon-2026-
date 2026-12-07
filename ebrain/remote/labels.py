"""Display names from untrusted OAuth client registration metadata."""

import unicodedata

from ebrain.engine.screening import redact

KNOWN = (
    ("chatgpt", "ChatGPT"),
    ("openai", "ChatGPT"),
    ("claude code", "Claude Code"),
    ("claude", "Claude"),
    ("cursor", "Cursor"),
    ("codex", "Codex"),
    ("hermes", "Hermes"),
    ("gemini", "Gemini CLI"),
)


def client_name(value: str | None) -> str:
    normalized = unicodedata.normalize("NFKC", value or "")
    clean = "".join(c for c in normalized if not unicodedata.category(c).startswith("C") and c not in "<>\"'&")
    return redact(" ".join(clean.split())).text[:40].strip()


def tool_label(value: str | None) -> str:
    name = client_name(value)
    match = next((label for fragment, label in KNOWN if fragment in name.casefold()), None)
    return match or (f"Other: {name}" if name else "Other tool")
