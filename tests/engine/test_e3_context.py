"""E3: the context of one person (E3-6 is multi-user and outside SCR-024). Synthetic data only."""

from engine_world import KEY, World, claim, day, decisions, depends, evidence, notices

from ebrain.contracts.vocabulary import ClaimStatus, EventType, ForgetTargetKind, RelationType
from ebrain.engine import contexts_needed, rank_memories


def says(world: World, at: str, content: str, *candidates: dict, **extra: object):
    return world.say(at, content, *candidates, kind="USER_STATEMENT", **extra)


def test_e3_1_project_specific_preferences_do_not_conflict():
    world = World()
    says(
        world,
        "2026-11-01",
        "SYNTHETIC: I use tabs in repo A.",
        claim("developer", "indentation", "tabs"),
        project="repo-a",
    )
    change = says(
        world,
        "2026-11-02",
        "SYNTHETIC: I use spaces in repo B.",
        claim("developer", "indentation", "spaces"),
        project="repo-b",
    )
    assert decisions(change) == [("COEXIST", "DIFFERENT_CONTEXT")]
    assert world.values("2026-11-03", project="repo-a") == ["tabs"]
    assert world.values("2026-11-03", project="repo-b") == ["spaces"]
    unspecified = world.at("2026-11-03")
    assert contexts_needed(unspecified) == ("project:repo-a", "project:repo-b")  # ask, do not guess
    assert contexts_needed(world.at("2026-11-03", project="repo-a")) == ()
    assert world.relations(RelationType.CONTRADICTS) == []


def test_e3_1_repository_scope_asks_for_context_instead_of_guessing():
    world = World()
    for repo, style in (("a", "tabs"), ("b", "spaces")):
        says(
            world,
            "2026-11-01",
            f"SYNTHETIC: I use {style} in repo {repo}.",
            claim("developer", "indentation", style, scope={"repo": repo}),
        )
    vague = says(world, "2026-11-02", "SYNTHETIC: I use tabs.", claim("developer", "indentation", "tabs"))
    assert decisions(vague) == [("QUARANTINE", "AMBIGUOUS_CONTEXT")]
    ranked = rank_memories(world.at("2026-11-03"), "what indentation does the developer use?", world.state)
    assert contexts_needed([r.memory for r in ranked]) == ("repository=a", "repository=b")


def test_e3_2_refinement_keeps_the_earlier_diet_as_history():
    world = World()
    says(
        world,
        "2026-10-01",
        "SYNTHETIC: I am vegetarian.",
        claim("user", "diet", "vegetarian", valid_from=day("2026-01-01")),
    )
    change = says(
        world,
        "2026-11-03",
        "SYNTHETIC: I now eat fish but no other meat.",
        claim("user", "diet", "pescatarian", valid_from=day("2026-11-03"), change_hint="REFINES"),
    )
    assert decisions(change) == [("MODIFY", "REFINES_EARLIER")]
    assert world.relations(RelationType.REFINES) == [("pescatarian", "vegetarian")]
    assert world.values("2026-11-04") == ["pescatarian"]
    assert world.values("2026-06-01", "2026-11-04", status=ClaimStatus.HISTORICAL) == ["vegetarian"]
    assert len(world.claims()) == 2  # nothing else is inferred


def employer_world(*, ended_explicitly: bool) -> tuple[World, object]:
    world = World()
    works_there = [depends("Priya", "primary employer")]
    since = {"valid_from": day("2026-01-01")}
    world.say(
        "2026-09-01",
        "SYNTHETIC record: Priya works at Acme, reports to Meera, sits in the Acme office and uses acme-vpn.",
        claim("Priya", "primary employer", "Acme", **since),
        claim("Priya", "manager", "Meera", depends_on=works_there, **since),
        claim("Priya", "office", "Acme office", depends_on=works_there, **since),
        claim("Priya", "vpn", "acme-vpn", depends_on=works_there, **since),
    )
    moved = {"valid_from": day("2026-11-03")}
    candidates = [claim("Priya", "primary employer", "Globex", change_hint="SUPERSEDES", **moved)]
    content = "SYNTHETIC record: Priya joined Globex on 3 Nov."
    if ended_explicitly:
        content += " She no longer reports to Meera and left the Acme office."
        candidates += [
            claim("Priya", "manager", "Meera", polarity="NEGATIVE", **moved),
            claim("Priya", "office", "Acme office", polarity="NEGATIVE", **moved),
        ]
    return world, world.say("2026-11-03", content, *candidates)


def test_e3_3_employer_change_closes_what_ended_and_reviews_the_rest():
    world, change = employer_world(ended_explicitly=True)
    assert decisions(change) == [
        ("REPLACE", "SUPERSEDES_EARLIER"),
        ("REPLACE", "NEGATION_ENDED_INTERVAL"),
        ("REPLACE", "NEGATION_ENDED_INTERVAL"),
    ]
    assert world.values("2026-11-10", predicate="primary employer") == ["Globex"]
    for old in ("Meera", "Acme office"):
        rows = world.current(world.claims(old)[0].id)
        assert [(v.status, v.valid_to) for v in rows] == [(ClaimStatus.HISTORICAL, day("2026-11-03"))]
    assert world.values("2026-11-10", status=ClaimStatus.NEEDS_REVIEW) == ["acme-vpn"]
    assert world.values("2026-11-10") == ["Globex", "not Acme office", "not Meera"]  # nothing invented
    assert world.values("2026-10-01", "2026-11-10", status=ClaimStatus.HISTORICAL) == [
        "Acme",
        "Acme office",
        "Meera",
        "acme-vpn",
    ]
    outcomes = sorted([e for e in change.events if e.type is EventType.REEVALUATED][0].payload["outcomes"].values())
    assert outcomes == ["REEVAL_CHANGED", "REEVAL_CHANGED", "REEVAL_STILL_NEEDS_REVIEW"]


def test_e3_3_without_explicit_endings_no_old_dependent_is_current():
    world, _ = employer_world(ended_explicitly=False)
    assert world.values("2026-11-10") == ["Globex"]
    assert world.values("2026-11-10", status=ClaimStatus.NEEDS_REVIEW) == ["Acme office", "Meera", "acme-vpn"]
    assert "Meera" in world.values("2026-10-01", "2026-11-10", status=ClaimStatus.HISTORICAL)


def test_e3_4_temporary_override_expires_by_itself():
    world = World()
    says(world, "2026-11-01", "SYNTHETIC: meetings are fine.", claim("user", "meetings", "meetings_ok"))
    change = says(
        world,
        "2026-11-28",
        "SYNTHETIC: no meetings from 29 Nov to 6 Dec.",
        claim(
            "user",
            "meetings",
            "no_meetings",
            temporal_kind="OVERRIDE",
            valid_from=day("2026-11-29"),
            valid_to=day("2026-12-06"),
        ),
    )
    assert decisions(change) == [("COEXIST", "TEMPORARY_OVERRIDE")]
    revision = world.state.revision
    assert world.values("2026-11-28", "2026-12-01") == ["meetings_ok"]
    assert world.values("2026-12-01", status=None) == ["no_meetings"]
    assert len(world.claims()) == 2  # the base stays stored
    for later in ("2026-12-06", "2026-12-20"):
        assert world.values(later, status=None) == ["meetings_ok"]
    assert world.state.revision == revision  # no re-ingestion


def test_e3_5_run_a_explicit_negation_closes_the_habit():
    world = World()
    says(
        world,
        "2026-10-01",
        "SYNTHETIC: I drink coffee.",
        claim("user", "drinks", "coffee", valid_from=day("2026-01-01")),
        session="habits",
    )
    change = says(
        world,
        "2026-11-03",
        "SYNTHETIC: I no longer drink coffee.",
        claim("user", "drinks", "coffee", polarity="NEGATIVE", valid_from=day("2026-11-03")),
    )
    assert decisions(change) == [("REPLACE", "NEGATION_ENDED_INTERVAL")]
    assert world.values("2026-11-10") == ["not coffee"]
    assert world.values("2026-06-01", "2026-11-10", status=ClaimStatus.HISTORICAL) == ["coffee"]
    again = world.say(
        "2026-11-11", "SYNTHETIC pasted answer: drinks coffee.", claim("user", "drinks", "coffee"), is_ebrain_echo=True
    )
    assert decisions(again)[0][0] in ("CORROBORATE", "REJECT")
    assert world.values("2026-11-12") == ["not coffee"]  # never reinserted as a positive fact


ADDRESS = "42 Imaginary Lane, Nowhereville"
PRIVATE = f"SYNTHETIC: my private address is {ADDRESS}."


def address(**extra: object) -> dict:
    return claim("user", "home address", ADDRESS, **extra)


def test_e3_5_run_b_forgotten_content_is_gone_and_cannot_return():
    world = World()
    says(world, "2026-11-01", PRIVATE, address(), session="private", origin_ref="synthetic/notes/address.txt")
    says(world, "2026-11-02", "SYNTHETIC pasted answer: " + PRIVATE, address(), is_ebrain_echo=True)
    memory = world.claims()[0]
    plan = world.engine.plan_forget(world.state, ForgetTargetKind.MEMORY, memory.id)
    assert any("not guaranteed to be detected" in w for w in plan.warnings)
    change = world.forget(ForgetTargetKind.MEMORY, memory.id, "2026-11-05")

    assert world.claims() == [] and len(change.forgotten_evidence_ids) == 2
    for known in ("2026-11-03", "2026-11-06"):  # overrides every historical cutoff
        assert world.at("2026-11-03", known) == ()
    stored = repr(
        (world.state.sessions, world.state.evidence, world.state.assertions, world.state.claims, world.state.versions)
    )
    records = repr((change.events, change.decisions, change.new_versions, change.closed_versions, plan))
    for secret in ("Imaginary", "Nowhereville", "synthetic/notes"):
        assert secret not in stored + records
    assert world.state.claims[0].id == memory.id and world.state.claims[0].forgotten_at  # content-free stub
    assert all(len(x.fingerprint) >= 32 for x in world.state.exclusions)

    attempts = [
        {"content": PRIVATE, "session": "private"},  # the same session
        {"content": PRIVATE},  # identical content elsewhere
        {"content": f"SYNTHETIC forwarded mail.\nPS: {PRIVATE} Regards."},  # wrapped
        {
            "content": f"SYNTHETIC new version of the note: moved. {ADDRESS}",
            "origin_ref": "synthetic/notes/address.txt",
        },
        {"content": f"SYNTHETIC card: {ADDRESS}"},  # only the forgotten value
    ]
    for attempt in attempts:
        content = attempt.pop("content")
        retry = says(world, "2026-11-07", content, address(), **attempt)
        assert decisions(retry) == [("REJECT", "FORGOTTEN_EXCLUDED")], content
        assert "FORGOTTEN_EXCLUDED" in notices(retry)
        assert retry.new_evidence == () and retry.events == ()
    resent = world.submission([evidence("e", PRIVATE, "USER_STATEMENT")], [address()])
    other_key = world.engine.submit(
        world.state, resent, known_at=day("2026-11-08"), new_id=world.new_id, fingerprint_key=KEY[::-1]
    )
    assert other_key.new_evidence  # fingerprints are keyed


def two_johns() -> World:
    world = World()
    for name, team in (("John Mathew", "platform"), ("John Dsouza", "payments")):
        says(
            world,
            "2026-11-01",
            f"SYNTHETIC: {name} is in the {team} team.",
            claim(name, "team", team, subject_aliases=["John"]),
        )
    return world


def test_e3_7_ambiguous_person_is_held_until_context_arrives():
    world = two_johns()
    assert len(world.claims()) == 2  # a shared nickname never merges people
    vague = says(world, "2026-11-02", "SYNTHETIC: John is on call this week.", claim("John", "on call", "this week"))
    assert decisions(vague) == [("QUARANTINE", "AMBIGUOUS_SUBJECT")]
    assert world.values("2026-11-02", predicate="on call") == []
    held = world.claims("this week")[0]

    clear = says(
        world,
        "2026-11-03",
        "SYNTHETIC: John from the payments team is on call this week.",
        claim("John", "on call", "this week", scope={"team": "payments"}),
    )
    assert decisions(clear) == [("ACCEPT", "NEW_KNOWLEDGE")]
    accepted = [
        m for m in world.at("2026-11-04") if m.claim.predicate == "on call" and m.status is ClaimStatus.ACCEPTED
    ]
    assert [m.claim.subject_norm for m in accepted] == ["john dsouza"]
    assert [v.status for v in world.current(held.id)] == [ClaimStatus.REJECTED]
    assert world.current(held.id)[0].reason_code == "AMBIGUITY_RESOLVED"


def test_e3_7_same_name_in_two_teams_is_ambiguous_without_the_team():
    world = World()
    for team, role in (("platform", "engineer"), ("payments", "analyst")):
        says(
            world,
            "2026-11-01",
            f"SYNTHETIC: John ({team}) is an {role}.",
            claim("John", "role", role, scope={"team": team}),
        )
    vague = says(world, "2026-11-02", "SYNTHETIC: John prefers mornings.", claim("John", "preference", "mornings"))
    assert decisions(vague) == [("QUARANTINE", "AMBIGUOUS_CONTEXT")]
    assert world.relations(RelationType.CONTRADICTS) == []


def test_e3_7_environments_are_separate_facts():
    world = World()
    for env, version in (("production", "3.12"), ("staging", "3.11")):
        world.say(
            "2026-11-01",
            f"SYNTHETIC: Server A {env} runs {version}.",
            claim("Server A", "python version", version, scope={"environment": env}),
        )
    now = world.at("2026-11-02")
    assert {(dict(m.claim.scope)["environment"], m.claim.value, m.status) for m in now} == {
        ("production", "3.12", ClaimStatus.ACCEPTED),
        ("staging", "3.11", ClaimStatus.ACCEPTED),
    }
    assert world.relations(RelationType.CONTRADICTS) == [] and world.relations(RelationType.SUPERSEDES) == []
