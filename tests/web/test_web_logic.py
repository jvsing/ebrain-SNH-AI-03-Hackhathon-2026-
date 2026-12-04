"""Labels, clocks, deep links and the Add Memory form."""

from datetime import date, time

import pytest
from web_fakes import MEMORY_ID, SNAPSHOT_ID, memory

from ebrain.contracts import views as v
from ebrain.contracts.vocabulary import ClaimStatus, Confidence, ResolutionAction, TemporalKind
from ebrain.web import logic


def test_every_status_action_and_confidence_has_words():
    assert set(logic.STATUS_LABELS) == set(ClaimStatus)
    assert set(logic.ACTION_LABELS) == set(ResolutionAction)
    assert set(logic.CONFIDENCE_LABELS) == set(Confidence)
    assert all(len(label.split(" ", 1)) == 2 for label in logic.STATUS_LABELS.values())  # glyph and text


@pytest.mark.parametrize("status", list(ClaimStatus))
def test_only_a_fresh_accepted_memory_is_called_current(status):
    for stale in (False, True):
        for historical in (False, True):
            label = logic.status_label(status, stale, historical)
            expected = status is ClaimStatus.ACCEPTED and not stale and not historical
            assert label.endswith("· current") is expected
    assert logic.is_current_truth(v.MemorySummary(**memory(status.value))) is (status is ClaimStatus.ACCEPTED)
    assert not logic.is_current_truth(v.MemorySummary(**memory(stale=True)))
    assert not logic.is_current_truth(v.MemorySummary(**memory(), in_effect=False))
    assert not logic.status_label(status, in_effect=False).endswith("· current")


def test_clocks_are_ist_and_a_missing_date_means_current():
    assert logic.clock(None, time(9, 0)) is None
    assert logic.clock(date(2026, 11, 26), None).isoformat() == "2026-11-26T00:00:00+05:30"
    assert logic.fmt_time(logic.clock(date(2026, 11, 26), time(14, 0))) == "26 Nov 2026, 14:00 IST"
    assert logic.fmt_time(None) == "Unknown"


def test_only_a_record_id_is_ever_taken_from_a_link():
    assert logic.parse_link(f"https://anything.invalid/x?snapshot={SNAPSHOT_ID}") == logic.Target(
        "snapshot", SNAPSHOT_ID
    )
    assert logic.parse_link(f"/?memory={MEMORY_ID}") == logic.Target("memory", MEMORY_ID)
    for bad in ("", "/?memory=1", "/?memory=../../v1/me", f"/?other={MEMORY_ID}", "javascript:alert(1)", "http://["):
        assert logic.parse_link(bad) is None
    assert logic.parse_uuid(f"urn:uuid:{MEMORY_ID}") is None


def draft(**claim):
    defaults = {"subject": "SYNTHETIC server", "predicate": "version", "value": "3.12"}
    return logic.Draft(
        source_label="SYNTHETIC log",
        content="SYNTHETIC: server migrated to 3.12.",
        claims=[logic.ClaimDraft(**{**defaults, **claim})],
    )


def test_the_form_builds_a_contract_submission_quoting_its_source():
    built, errors = logic.build_submission(
        draft(scope="environment = synthetic", aliases="srv-a, , server-a", depends_on="db | version | env=x; a=b"),
        "abc12345",
        "key-12345678",
        True,
    )
    assert not errors and built.dry_run and built.session.agent_kind.value == "WEB"
    claim = built.candidates[0]
    assert claim.excerpt == built.evidence[0].content and claim.evidence_ref == built.evidence[0].ref
    assert claim.scope == {"environment": "synthetic"} and claim.subject_aliases == ["srv-a", "server-a"]
    assert claim.depends_on[0].scope == {"env": "x", "a": "b"}
    assert built.session.project == "general" and built.evidence[0].declared_trust is None


@pytest.mark.parametrize(
    "change",
    [
        {"excerpt": "SECRET-LOOKING words that are not in the source"},
        {"subject": " "},
        {"scope": "no equals sign"},
        {"scope": "a=1\na=2"},
        {"depends_on": "only-a-subject"},
        {"temporal_kind": TemporalKind.OVERRIDE},
        {"valid_from": logic.clock(date(2026, 11, 2), None), "valid_to": logic.clock(date(2026, 11, 1), None)},
        {"aliases": ",".join(str(n) for n in range(9))},
    ],
)
def test_invalid_drafts_send_nothing_and_do_not_echo_the_input(change):
    built, errors = logic.build_submission(draft(**change), "abc12345", "key-12345678", False)
    assert built is None and errors
    assert "SECRET-LOOKING" not in " ".join(errors)


def test_a_source_is_required():
    built, errors = logic.build_submission(logic.Draft(), "abc12345", "key-12345678", False)
    assert built is None and len(errors) == 2


def test_the_same_draft_keeps_its_key_and_a_changed_draft_gets_a_new_one():
    first, _ = logic.build_submission(draft(), "nonce-one", "key-12345678", True)
    again, _ = logic.build_submission(draft(), "nonce-two", "key-87654321", False)
    other, _ = logic.build_submission(draft(value="3.13"), "nonce-one", "key-12345678", True)
    assert logic.fingerprint(first) == logic.fingerprint(again) != logic.fingerprint(other)
    key = logic.save_key("0123456789abcdef", logic.fingerprint(first))
    assert key == logic.save_key("0123456789abcdef", logic.fingerprint(again)) and 8 <= len(key) <= 100
