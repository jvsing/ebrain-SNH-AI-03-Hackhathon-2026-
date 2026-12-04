"""Add Memory (P05): a structured form that builds a contract Submission (D-61). E-BRAIN decides; nothing
here claims that a submitted claim is accepted."""

import secrets

import streamlit as st

from ebrain.contracts import views as v
from ebrain.contracts.submission import MAX_CONTENT
from ebrain.contracts.vocabulary import ChangeHint, Modality, Polarity, SourceKind, TemporalKind
from ebrain.web import logic
from ebrain.web.ui import loading
from ebrain.web.ui.common import Context, decisions, failure, header, notice, plain

MAX_FORM_CLAIMS = 5
PREFILL = "prefill_add"
HINTS: tuple[ChangeHint | None, ...] = (None, *ChangeHint)
POLARITIES: tuple[Polarity, ...] = tuple(Polarity)
MODALITIES: tuple[Modality, ...] = tuple(Modality)
LAYERS: tuple[TemporalKind, ...] = tuple(TemporalKind)
SOURCES: tuple[SourceKind, ...] = tuple(SourceKind)


def clear_form() -> None:
    for key in list(st.session_state.keys()):
        if str(key).startswith("add_"):
            del st.session_state[key]


def _apply_prefill() -> None:
    prefill: dict[str, str] | None = st.session_state.pop(PREFILL, None)
    if prefill is None:
        return
    clear_form()
    st.session_state["add_project"] = prefill.get("project", "general")
    for name in ("subject", "predicate", "scope"):
        st.session_state[f"add_c0_{name}"] = prefill.get(name, "")


def _claim_inputs(i: int) -> logic.ClaimDraft:
    key = f"add_c{i}_"
    with st.container(border=True):
        st.markdown(f"**Claim {i + 1}**")
        subject = st.text_input("Subject *", key=key + "subject", max_chars=200, help="What the claim is about.")
        predicate = st.text_input("Property *", key=key + "predicate", max_chars=200, help="Which fact about it.")
        value = st.text_area("Value *", key=key + "value", max_chars=2000, height=80)
        excerpt = st.text_area(
            "Exact quote from the source text (empty = the whole text)", key=key + "excerpt", max_chars=2000, height=80
        )
        scope = st.text_area("Scope, one key=value per line (optional)", key=key + "scope", height=80)
        st.caption("Dates are optional. An unknown date stays blank; the upload time is never used instead.")
        left, right = st.columns(2)
        from_day = left.date_input("Valid from: date", value=None, key=key + "from_day", format="YYYY-MM-DD")
        from_time = right.time_input("Valid from: time, IST", value=None, key=key + "from_time")
        left, right = st.columns(2)
        to_day = left.date_input("Valid to: date", value=None, key=key + "to_day", format="YYYY-MM-DD")
        to_time = right.time_input("Valid to: time, IST", value=None, key=key + "to_time")
        with st.expander("More options"):
            aliases = st.text_input("Other names of the subject, comma separated", key=key + "aliases")
            polarity = st.selectbox(
                "Polarity", POLARITIES, key=key + "polarity", format_func=lambda x: logic.words(x.value)
            )
            modality = st.selectbox(
                "Kind of statement", MODALITIES, key=key + "modality", format_func=lambda x: logic.words(x.value)
            )
            temporal = st.selectbox(
                "Time layer",
                LAYERS,
                key=key + "temporal",
                format_func=lambda x: logic.words(x.value),
                help="An override applies only inside a bounded valid range, so it needs both dates.",
            )
            hint = st.selectbox(
                "Change hint",
                HINTS,
                key=key + "hint",
                format_func=lambda x: "None" if x is None else logic.words(x.value),
                help="What you believe this does to an existing memory. A hint never forces an outcome.",
            )
            depends = st.text_area(
                "Depends on, one per line: subject | property | key=value; key=value", key=key + "depends", height=80
            )
    return logic.ClaimDraft(
        subject=subject,
        aliases=aliases,
        predicate=predicate,
        value=value,
        scope=scope,
        excerpt=excerpt,
        polarity=polarity,
        modality=modality,
        temporal_kind=temporal,
        valid_from=logic.clock(from_day, from_time),
        valid_to=logic.clock(to_day, to_time),
        change_hint=hint,
        depends_on=depends,
    )


def _draft() -> logic.Draft:
    st.session_state.setdefault("add_project", "general")
    st.session_state.setdefault("add_source_kind", SourceKind.USER_STATEMENT)
    st.session_state.setdefault("add_claims", 1)
    project = st.text_input("Project label", key="add_project", max_chars=200, help="A label only.")
    title = st.text_input("Title (optional)", key="add_title", max_chars=200)

    st.subheader("Source")
    kind = st.selectbox("Kind of source", SOURCES, key="add_source_kind", format_func=lambda x: logic.SOURCE_LABELS[x])
    label = st.text_input("Source name or reference *", key="add_source_label", max_chars=200)
    content = st.text_area("Source text *", key="add_content", max_chars=MAX_CONTENT, height=160)
    st.caption("Do not paste secrets or other people's personal data.")
    origin = st.text_input("Origin: file, commit or address (optional)", key="add_origin", max_chars=200)
    author = st.text_input("Author, if it is not you (optional)", key="add_author", max_chars=200)
    unverified = st.checkbox("Treat this source as unverified (can only lower its trust)", key="add_unverified")
    echo = st.checkbox("This text came from E-BRAIN itself (it will never count as support)", key="add_echo")

    st.subheader("Claims")
    count = st.number_input("Number of claims", min_value=0, max_value=MAX_FORM_CLAIMS, step=1, key="add_claims")
    if int(count) == 0:
        st.caption("With no claims, only the source is submitted; no memory is proposed.")
    claims = [_claim_inputs(i) for i in range(int(count))]
    return logic.Draft(
        project=project,
        title=title,
        author=author,
        source_kind=kind,
        source_label=label,
        origin_ref=origin,
        content=content,
        unverified=unverified,
        echo=echo,
        claims=claims,
    )


def _notices(items: list[v.SubmissionNotice]) -> None:
    for item in items:
        where = ""
        if item.candidate_index is not None:
            where += f" · claim {item.candidate_index + 1}"
        if item.evidence_ref:
            where += f" · {item.evidence_ref}"
        plain(f"⚠ Notice: {item.code}{where}")


def render(ctx: Context) -> None:
    header("Add Memory", subtitle="One source and the claims it supports · submitting is not the same as acceptance.")
    _apply_prefill()
    st.markdown(
        "Submit a source and the claims it supports. E-BRAIN validates and decides: submitting is not the same "
        "as being accepted. Unsaved drafts are lost when you leave this page."
    )
    draft = _draft()
    nonce: str = st.session_state.setdefault("add_nonce", secrets.token_hex(8))
    probe, errors = logic.build_submission(draft, nonce, "probe-key-only", True)
    current = logic.fingerprint(probe) if probe else None
    saved = current is not None and st.session_state.get("add_saved") == current

    left, middle, right = st.columns(3)
    preview = left.button("Preview (stores nothing)", key="add_preview_button", type="secondary")
    save = middle.button("Save to memory", key="add_save_button", disabled=saved, type="primary")
    right.button("Start a new entry", key="add_reset_button", on_click=clear_form, type="tertiary")
    if saved:
        st.caption("This exact draft was already saved. Change it or start a new entry.")

    if (preview or save) and errors:
        notice("error", "**Fix these before sending.** Nothing was sent.")
        for error in errors:
            plain(error)
    elif preview and current:
        _preview(ctx, draft, nonce, current)
    elif save and current and not saved:
        _save(ctx, draft, nonce, current)

    stored = st.session_state.get("add_preview")
    if stored is not None:
        fingerprint, result = stored
        st.subheader("Preview: nothing has been stored")
        if fingerprint != current:
            notice("warning", "The draft changed since this preview. Preview again.")
        else:
            decisions(ctx, result.decisions, "preview", links=False)
            _notices(result.notices)

    receipt: v.SubmissionResult | None = st.session_state.get("add_receipt")
    if receipt is not None:
        st.subheader("Last saved submission")
        notice("success", "**Submitted.** The decisions below say what E-BRAIN did with each claim.")
        plain(f"Session ID: {receipt.session_id} · knowledge revision {receipt.revision}")
        decisions(ctx, receipt.decisions, "receipt", links=True)
        _notices(receipt.notices)


def _preview(ctx: Context, draft: logic.Draft, nonce: str, current: str) -> None:
    st.session_state.pop("add_preview", None)
    submission, _ = logic.build_submission(draft, nonce, f"web-preview-{secrets.token_hex(12)}", True)
    if submission is None:
        return
    loading.tick("Previewing the submission")
    with st.spinner("Previewing…"):
        outcome = ctx.api.submit(submission)
    if not outcome.ok or outcome.value is None:
        failure(outcome, "add_preview", retry=False)
    elif not outcome.value.dry_run:
        notice("error", "The server did not treat this as a preview. Check **Sources and sessions**.")
    else:
        st.session_state["add_preview"] = (current, outcome.value)


def _save(ctx: Context, draft: logic.Draft, nonce: str, current: str) -> None:
    submission, _ = logic.build_submission(draft, nonce, logic.save_key(nonce, current), False)
    if submission is None:
        return
    st.session_state.pop("add_receipt", None)
    loading.tick("Saving the submission")
    with st.spinner("Saving…"):
        outcome = ctx.api.submit(submission)
        result = outcome.value if outcome.ok else None
        stored = result is not None and not result.dry_run and result.session_id is not None
        if stored:
            # Recorded before anything else can interrupt the run.
            st.session_state["add_saved"] = current
            st.session_state["add_receipt"] = result
            st.session_state["add_nonce"] = secrets.token_hex(8)
            st.session_state.pop("add_preview", None)
    if stored:
        st.rerun()
    if outcome.ok:
        notice("error", "The server's answer does not confirm a save. Check **Sources and sessions**.")
        return
    failure(outcome, "add_save", retry=False)
    if outcome.uncertain_write:
        st.caption("Saving this unchanged draft again sends the same idempotency key, so it is not stored twice.")
