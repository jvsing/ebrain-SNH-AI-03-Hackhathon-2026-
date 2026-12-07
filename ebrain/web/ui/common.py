"""Shared components and states (docs/archive/04-ux.md §4-§6).

Rule for this package: st.markdown, st.caption, labels and headings receive only text written here or
contract enum words. Anything a person, agent or server record supplied goes through `plain` or `block`.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

import streamlit as st
from streamlit.navigation.page import StreamlitPage

from ebrain.contracts import views as v
from ebrain.web import logic
from ebrain.web.client import ApiClient, Kind, Outcome
from ebrain.web.ui import loading

ENDED = "Your session is no longer active. Sign in again."
NOT_ELIGIBLE = "This account cannot use the pilot. It needs exactly one verified GitHub identity."

GLYPHS = {"info": "ⓘ", "warning": "⚠ **Warning**", "error": "✕ **Error**", "success": "✓", "empty": "○"}
NoticeLevel = Literal["info", "warning", "error", "success", "empty"]


@dataclass
class Context:
    api: ApiClient
    me: v.Me
    pages: dict[str, StreamlitPage] = field(default_factory=dict)

    def go(self, page: str, **params: str) -> None:
        """Moves inside this browser session. A full page load would end it."""
        st.switch_page(self.pages[page], query_params=params or None)


def reset_user_state() -> None:
    """Sign-out, a refused session or another account leaves nothing of the old one behind (FR-005)."""
    for key in list(st.session_state.keys()):
        if key != "flash":
            del st.session_state[key]


def end_session(message: str) -> None:
    reset_user_state()
    st.session_state["flash"] = message
    st.query_params.clear()
    st.rerun()


def notice(level: NoticeLevel, text: str) -> None:
    """Monochrome notice, glyph and words (O-4). `text` is markdown: pass only text written in this package."""
    with st.container(border=True):
        st.markdown(f"{GLYPHS[level]} {text}")


def plain(text: str) -> None:
    st.text(text)


def block(text: str) -> None:
    st.code(text, language=None, wrap_lines=True)


def header(title: str, read_only: bool = False, subtitle: str | None = None) -> None:
    st.title(title)
    st.caption(
        subtitle
        if subtitle is not None
        else "Personal workspace · private to you" + (" · Read-only" if read_only else "")
    )


@contextmanager
def step(number: int, title: str) -> Iterator[None]:
    """One numbered step of a guided page. `title` is package text."""
    with st.container(border=True):
        st.markdown(f"#### {number}. {title}")
        yield


def locked_card(title: str, guidance: str, prompt: str) -> None:
    """A feature the website does not offer yet, and how to do it today. All three are package text."""
    with st.container(border=True, height="stretch"):
        st.markdown(f"**{title}**")
        st.caption("◌ Coming soon on the website")
        st.markdown(guidance)
        block(prompt)


READ_MESSAGES: dict[Kind, tuple[NoticeLevel, str]] = {
    Kind.NOT_AVAILABLE: (
        "empty",
        "**Not available yet.** This server does not offer this operation, so nothing is shown.",
    ),
    Kind.NOT_FOUND: ("empty", "**Unavailable.**"),
    Kind.NOTICE_REQUIRED: ("warning", "The pilot notice must be acknowledged before this can be used."),
    Kind.STALE: ("warning", "This changed since the preview. Review again."),
    Kind.CONFLICT: ("warning", "The request does not fit the current state."),
    Kind.INVALID: ("error", "The server refused this input."),
    Kind.BUSY: ("warning", "Too many requests. Wait a moment, then try again."),
    Kind.UNAVAILABLE: ("error", "The service cannot do this right now."),
    Kind.FAILED: ("error", "Something went wrong on the server."),
    Kind.BAD_RESPONSE: ("error", "The server answered in an unexpected form, so nothing is shown."),
    Kind.NOT_SENT: ("error", "The API could not be reached. Nothing was sent."),
    Kind.NO_ANSWER: ("error", "The API did not answer."),
}


def failure[T](outcome: Outcome[T], key: str, retry: bool = True) -> None:
    """The safe, honest state for any call that did not succeed. A write is never repeated from here."""
    if outcome.kind is Kind.SIGNED_OUT:
        end_session(ENDED)
    if outcome.kind is Kind.NOT_ELIGIBLE:
        end_session(NOT_ELIGIBLE)
    level, message = READ_MESSAGES.get(outcome.kind, ("error", "This did not work."))
    notice(level, message)
    if outcome.uncertain_write:
        notice(
            "warning",
            "It is **not known** whether the change was applied. Nothing was retried. Check before doing it again.",
        )
    if outcome.code:
        plain(f"Reference: {outcome.code} · {outcome.request_id}")
    if retry and not outcome.write and outcome.kind is not Kind.NOT_FOUND:
        st.button("Retry", key=f"retry_{key}")


def load[T](call: Callable[[], Outcome[T]], key: str, label: str = "Loading…") -> T | None:
    """One read with its loading, error and retry states. None means the failure is already on screen."""
    loading.tick(label.rstrip("…"))
    with st.spinner(label):
        outcome = call()
    if outcome.ok:
        return outcome.value
    failure(outcome, key)
    return None


def memory_card(ctx: Context, memory: v.MemorySummary, key: str, historical: bool = False, link: bool = True) -> None:
    with st.container(border=True):
        label = logic.status_label(memory.status, memory.stale, historical, memory.in_effect)
        st.markdown(f"**{label}** · {logic.CONFIDENCE_LABELS[memory.confidence]}")
        plain(f"{memory.subject} · {memory.predicate}")
        block(memory.value)
        plain(
            f"Project label: {memory.project}\n"
            f"Scope: {logic.fmt_scope(memory.scope)}\n"
            f"Layer: {logic.words(memory.layer.value)}\n"
            f"Valid: {logic.fmt_range(memory.valid_from, memory.valid_to)}\n"
            f"Why: {memory.explanation} [{memory.reason_code}]"
        )
        if link and st.button("Open record, evidence and history", key=f"open_{key}"):
            ctx.go("evidence", memory=str(memory.memory_id))


def evidence_card(ctx: Context, item: v.EvidenceView, key: str) -> None:
    with st.container(border=True):
        role = "Supports" if item.role.value == "SUPPORTS" else "Opposes"
        independence = "independent" if item.independent else "not independent"
        st.markdown(f"**{role}** · Trust: {logic.words(item.trust_class.value)} · {independence}")
        if item.is_ebrain_echo:
            st.markdown("◌ Echo of E-BRAIN's own text: it never counts as support.")
        plain(
            f"Source: {item.source_label} ({logic.words(item.source_kind.value)})\n"
            f"Submitted via: {item.agent_label or logic.words(item.agent_kind.value)}\n"
            f"Author label: {item.author_label or 'not given'}\n"
            f"Origin: {item.origin_ref or 'not given'}\n"
            f"Observed: {logic.fmt_time(item.observed_at)}\n"
            f"Evidence ID: {item.evidence_id}"
        )
        block(item.excerpt)
        if st.button("Open source session", key=f"source_{key}"):
            open_session(ctx, item.session_id)


def open_session(ctx: Context, session_id: UUID) -> None:
    st.session_state["source_session"] = session_id
    ctx.go("sources")


def decisions(ctx: Context, items: list[v.DecisionView], key: str, links: bool) -> None:
    if not items:
        notice("empty", "No decisions were returned.")
    for number, item in enumerate(items):
        with st.container(border=True):
            claim = f"Claim {item.candidate_index + 1}" if item.candidate_index is not None else "Related memory"
            st.markdown(f"**{logic.ACTION_LABELS[item.action]}** · {claim}")
            plain(f"{item.explanation} [{item.reason_code}]")
            if item.affected_memory_ids:
                plain(f"Other memories affected: {len(item.affected_memory_ids)}")
            if links and item.memory_id and st.button("Open record", key=f"decision_{key}_{number}"):
                ctx.go("evidence", memory=str(item.memory_id))


def versions(items: list[v.MemoryVersionView]) -> None:
    st.subheader("Recorded versions")
    st.caption("Valid = true in the world. Known = when E-BRAIN held this. History is read-only.")
    if not items:
        notice("empty", "No versions were returned.")
    for item in sorted(items, key=lambda x: x.known_from, reverse=True):
        with st.container(border=True):
            # A recorded version never reads as current truth; the record above states the present status.
            age = "latest recorded version" if item.known_to is None else "earlier version"
            label = f"{logic.STATUS_LABELS[item.status]} · {age}"
            st.markdown(f"**{label}** · {logic.CONFIDENCE_LABELS[item.confidence]}")
            plain(
                f"Known: {logic.fmt_time(item.known_from)} → {logic.fmt_time(item.known_to, 'still known')}\n"
                f"Valid: {logic.fmt_range(item.valid_from, item.valid_to)}\n"
                f"Why: {item.explanation} [{item.reason_code}]"
            )


def clock_inputs(prefix: str) -> None:
    for clock, title in (("valid", "Valid at"), ("known", "Known at")):
        left, right = st.columns(2)
        left.date_input(
            f"{title}: date (empty = current)", value=None, key=f"{prefix}_{clock}_day", format="YYYY-MM-DD"
        )
        right.time_input(f"{title}: time, IST (empty = 00:00)", value=None, key=f"{prefix}_{clock}_time")
