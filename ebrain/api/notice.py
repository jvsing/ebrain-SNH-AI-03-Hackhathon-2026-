"""The current retention notice (FR-050, BR-045). Changing the text means a new version, acknowledged again."""

from ebrain.contracts import views

NOTICE_VERSION = "mvp-1-2026-12-03"

_PARAGRAPHS = (
    "E-BRAIN pilot notice.",
    "This pilot ends 26 Dec 2026, 08:00 IST. Its data is deleted on 9 Jan 2027, 08:00 IST. "
    "This build offers no export.",
    "Signing in with GitHub creates an account record at our authentication provider (Supabase).",
    "After you acknowledge this notice, E-BRAIN stores what you or your agents submit to your private Personal "
    "workspace: sessions, source text, the claims drawn from it, and the evidence records of your questions.",
    "Do not store secrets or other people's personal data. Secret and prompt-injection screening use fixed "
    "patterns and do not catch everything.",
    "Forget cannot be undone. Copies that already left E-BRAIN are not recalled, a reworded copy may not be "
    "recognised, and no claim is made that provider backups are erased at once.",
)

NOTICE_TEXT = "\n\n".join(_PARAGRAPHS)


def current() -> views.NoticeView:
    return views.NoticeView(version=NOTICE_VERSION, text=NOTICE_TEXT)
