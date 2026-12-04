"""Ask Memory (P04): keyword retrieval, current or at chosen clocks, with the stored evidence snapshot."""

from dataclasses import dataclass

import streamlit as st
from pydantic import ValidationError

from ebrain.contracts import views as v
from ebrain.web import logic
from ebrain.web.ui import loading
from ebrain.web.ui.common import Context, block, clock_inputs, failure, header, memory_card, notice, plain


@dataclass(frozen=True)
class Answered:
    result: v.AskResult
    historical: bool
    scope: dict[str, str]


def _use_project(label: str) -> None:
    st.session_state["ask_project"] = label


def _use_scope(entry: str) -> None:
    st.session_state["ask_scope"] = logic.with_scope_entry(st.session_state.get("ask_scope", ""), entry)


def render(ctx: Context) -> None:
    header("Ask Memory", subtitle="Keyword search over your stored memory · it does not generate or guess.")
    question = st.text_input("Question", key="ask_question", max_chars=500)
    with st.expander("Narrow this search (optional)"):
        project = st.text_input("Project label (optional)", key="ask_project", max_chars=200)
        scope_text = st.text_area("Scope, one key=value per line (optional)", key="ask_scope", height=80)
        clock_inputs("ask")
    if st.button("Ask", key="ask_submit", type="primary"):
        st.session_state.pop("ask_result", None)
        if not question.strip():
            notice("error", "Enter a question.")
        else:
            valid = logic.clock(st.session_state.get("ask_valid_day"), st.session_state.get("ask_valid_time"))
            known = logic.clock(st.session_state.get("ask_known_day"), st.session_state.get("ask_known_time"))
            try:
                scope = logic.parse_scope(scope_text)
                request = v.AskRequest(
                    question=question, project=project.strip() or None, scope=scope, valid_at=valid, known_at=known
                )
            except ValidationError:
                notice("error", "Check the input: a question of up to 500 characters, and up to 8 scope entries.")
            except ValueError:
                notice("error", "Check the scope: write each entry once, as key=value, one per line.")
            else:
                loading.tick("Searching stored memory")
                with st.spinner("Searching stored memory…"):
                    outcome = ctx.api.ask(request)
                if outcome.ok and outcome.value is not None:
                    historical = valid is not None or known is not None
                    st.session_state["ask_result"] = Answered(outcome.value, historical, scope)
                else:
                    failure(outcome, "ask", retry=False)
                    st.caption("Press Ask to try again.")

    answered: Answered | None = st.session_state.get("ask_result")
    if answered is None:
        st.caption("Ask answers only from your stored memory. It does not generate or guess.")
        return
    _answer(ctx, answered)


def _answer(ctx: Context, answered: Answered) -> None:
    result, historical = answered.result, answered.historical
    st.subheader("Answer")
    if historical:
        notice("info", "**Historical view · read-only.** This is not necessarily what is true now.")
    plain(f"Question asked: {result.question}")
    if answered.scope:
        plain(f"Scope asked: {logic.fmt_scope(answered.scope)}")
    plain(
        f"Mode: Keyword · Valid at {logic.fmt_time(result.valid_at)} · Known at {logic.fmt_time(result.known_at)}\n"
        "This is the answer as returned then. Ask again for the latest."
    )
    if result.needs_context:
        notice("warning", "**More context is needed.** Choose one, then press Ask again. Nothing is guessed.")
        for number, option in enumerate(result.needs_context):
            block(option)
            if option.startswith(logic.PROJECT_CHOICE):
                label = option.removeprefix(logic.PROJECT_CHOICE)
                st.button("Use this project label", key=f"context_{number}", on_click=_use_project, args=(label,))
            else:
                st.button("Use this scope", key=f"context_{number}", on_click=_use_scope, args=(option,))
    if result.unknown:
        notice("empty", "**Unknown.** No eligible stored memory answers this.")

    wanted = [m for m in result.answers if (m.status.value == "ACCEPTED" and not m.stale)]
    others = [m for m in result.answers if m not in wanted]
    if wanted:
        st.markdown("**Accepted at the selected times**" if historical else "**Accepted, current**")
        for memory in wanted:
            memory_card(ctx, memory, f"ask_{memory.memory_id}", historical)
    elif others:
        notice("warning", "**No accepted answer.** The related records below are not current truth.")
    if others:
        st.markdown("**Other related records (not current truth)**")
        for memory in others:
            memory_card(ctx, memory, f"ask_{memory.memory_id}", historical)

    if result.snapshot_id and st.button("Show the evidence for this answer", key="ask_evidence"):
        ctx.go("evidence", snapshot=str(result.snapshot_id))
    if st.button("Close answer", key="ask_close"):
        del st.session_state["ask_result"]
        st.rerun()
