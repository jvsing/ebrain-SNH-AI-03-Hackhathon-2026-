"""E1: infrastructure drift. Recorded candidate submissions on fixed UTC clocks; synthetic data only."""

from dataclasses import replace

from engine_world import World, claim, day, decisions, depends

from ebrain.contracts.vocabulary import ClaimStatus, Confidence, EventType, RelationType, ResolutionAction
from ebrain.engine import contexts_needed

PROD = {"environment": "production"}
VERSION = "python version"


def runtime(value: str, **extra: object) -> dict:
    return claim("Server A", VERSION, value, scope=PROD, **extra)


def jan_document(world: World, at: str = "2026-01-01") -> None:
    world.say(
        at,
        "SYNTHETIC infra document: Server A production runs Python 3.10.",
        runtime("3.10", valid_from=day("2026-01-01")),
    )


def nov_migration(world: World, at: str = "2026-11-03"):
    return world.say(
        at,
        "SYNTHETIC deploy log: server-a production migrated to Python 3.12.",
        claim(
            "server-a", VERSION, "3.12", scope={"env": "prod"}, valid_from=day("2026-11-03"), change_hint="SUPERSEDES"
        ),
        kind="LOG",
    )


def test_e1_1_clean_supersession():
    world = World()
    jan_document(world)
    change = nov_migration(world)
    assert decisions(change) == [("REPLACE", "SUPERSEDES_EARLIER")]
    assert world.values("2026-03-01", "2026-12-01", status=ClaimStatus.HISTORICAL) == ["3.10"]
    assert world.values("2026-12-01") == ["3.12"]
    assert world.values("2026-11-03", "2026-12-01") == ["3.12"]  # end exclusive
    old = world.memory(world.at("2026-03-01", "2026-12-01"), "3.10")
    assert (old.version.valid_from, old.version.valid_to) == (day("2026-01-01"), day("2026-11-03"))
    assert world.relations(RelationType.SUPERSEDES) == [("3.12", "3.10")]
    assert len(world.claims()) == 2
    assert world.values("2026-11-02", "2026-11-02", status=None) == ["3.10"]  # what was believed before the change


def test_e1_2_out_of_order_history_is_inserted_without_changing_earlier_knowledge():
    world = World()
    world.say(
        "2026-11-05",
        "SYNTHETIC log: Server A production uses Python 3.12 since 3 Nov.",
        runtime("3.12", valid_from=day("2026-11-03")),
        kind="LOG",
    )
    change = world.say(
        "2026-11-20",
        "SYNTHETIC authoritative record: Python 3.10 was effective from 1 Jan.",
        runtime("3.10", valid_from=day("2026-01-01")),
    )
    assert decisions(change) == [("COEXIST", "HISTORICAL_INSERTED")]

    def check(target: World) -> None:
        assert target.values("2026-12-01") == ["3.12"]
        old = target.memory(target.at("2026-03-01", "2026-12-01"), "3.10")
        assert old.status is ClaimStatus.HISTORICAL
        assert old.version.valid_to == day("2026-11-03")
        assert target.at("2026-03-01", "2026-11-19") == ()  # not yet recorded then

    check(world)
    # Restart: the same records reloaded in another order, with a new engine.
    restarted = World()
    restarted.state = replace(
        world.state,
        **{
            name: tuple(reversed(getattr(world.state, name)))
            for name in ("sessions", "evidence", "assertions", "claims", "versions", "supports", "relations")
        },
    )
    check(restarted)


def test_e1_3_retroactive_correction_of_the_effective_date():
    world = World()
    jan_document(world)
    world.say(
        "2026-10-12",
        "SYNTHETIC log: migration to Python 3.12 effective 10 Oct.",
        runtime("3.12", valid_from=day("2026-10-10")),
        kind="LOG",
    )
    change = world.say(
        "2026-10-20",
        "SYNTHETIC correction: the migration to Python 3.12 was effective 3 Oct.",
        runtime("3.12", valid_from=day("2026-10-03"), change_hint="CORRECTS"),
        kind="LOG",
    )
    assert decisions(change) == [("MODIFY", "EFFECTIVE_DATE_REVISED")]
    assert world.values("2026-10-05", "2026-10-15", status=None) == ["3.10"]
    assert world.values("2026-10-05", "2026-10-25") == ["3.12"]
    assert world.values("2026-10-05", "2026-10-25", status=None) == ["3.12"]
    old, new = world.claims("3.10")[0], world.claims("3.12")[0]
    assert {v.claim_id for v in change.new_versions} == {old.id, new.id}  # both neighbours versioned
    assert {v.claim_id for v in change.closed_versions} == {old.id, new.id}
    assert world.current(old.id)[0].valid_to == world.current(new.id)[0].valid_from == day("2026-10-03")
    believed = world.memory(world.at("2026-10-10", "2026-10-15"), "3.12")
    assert believed.version.valid_from == day("2026-10-10")  # the earlier belief is kept


def rollback(world: World):
    return world.say(
        "2026-12-01",
        "SYNTHETIC log: Server A production rolled back to Python 3.10.",
        runtime("3.10", valid_from=day("2026-12-01"), change_hint="SUPERSEDES"),
        kind="LOG",
    )


def test_e1_4_rollback_is_a_new_episode():
    world = World()
    jan_document(world)
    nov_migration(world)
    assert decisions(rollback(world)) == [("REPLACE", "SUPERSEDES_EARLIER")]
    assert len(world.claims("3.10")) == 2 and len(world.claims()) == 3
    for valid, value in (("2026-06-01", "3.10"), ("2026-11-15", "3.12"), ("2026-12-02", "3.10")):
        assert world.values(valid, "2026-12-02", status=None) == [value]
    first = world.memory(world.at("2026-06-01", "2026-12-02"), "3.10")
    last = world.memory(world.at("2026-12-02"), "3.10")
    assert first.claim.id != last.claim.id


def test_e1_4_late_arriving_middle_value_splits_two_statements_of_one_value():
    world = World()
    jan_document(world)
    world.say(
        "2026-12-01",
        "SYNTHETIC log: Server A production is on 3.10 on 1 Dec.",
        runtime("3.10", valid_from=day("2026-12-01")),
        kind="LOG",
    )
    assert len(world.claims()) == 1
    nov_migration(world, "2026-12-02")
    assert len(world.claims("3.10")) == 2
    for valid, value in (("2026-06-01", "3.10"), ("2026-11-15", "3.12"), ("2026-12-02", "3.10")):
        assert world.values(valid, "2026-12-02", status=None) == [value]


def test_e1_5_partial_migration_coexists_across_worker_scopes():
    world = World()
    workers = ("w1", "w2", "w3")
    world.say(
        "2026-11-01",
        "SYNTHETIC inventory: workers w1, w2 and w3 run Python 3.10.",
        *[claim("workers", VERSION, "3.10", scope={"worker": w}, valid_from=day("2026-01-01")) for w in workers],
    )
    change = world.say(
        "2026-11-03",
        "SYNTHETIC log: workers w1 and w2 migrated to Python 3.12.",
        *[claim("workers", VERSION, "3.12", scope={"worker": w}, valid_from=day("2026-11-03")) for w in workers[:2]],
        kind="LOG",
    )
    assert decisions(change) == [("REPLACE", "SUPERSEDES_EARLIER")] * 2
    now = world.at("2026-12-01")
    assert {dict(m.claim.scope)["worker"]: (m.claim.value, m.status) for m in now} == {
        "w1": ("3.12", ClaimStatus.ACCEPTED),
        "w2": ("3.12", ClaimStatus.ACCEPTED),
        "w3": ("3.10", ClaimStatus.ACCEPTED),
    }
    assert world.relations(RelationType.CONTRADICTS) == []
    assert contexts_needed(now) == ("worker=w1", "worker=w2", "worker=w3")

    added = world.say(
        "2026-11-04",
        "SYNTHETIC note: new worker w4 runs 3.11.",
        claim("workers", VERSION, "3.11", scope={"worker": "w4"}),
    )
    assert decisions(added) == [("COEXIST", "DIFFERENT_CONTEXT")]

    uniform = world.say("2026-11-05", "SYNTHETIC note: the workers run 3.12.", claim("workers", VERSION, "3.12"))
    assert decisions(uniform) == [("QUARANTINE", "AMBIGUOUS_CONTEXT")]  # not uniformly 3.12
    assert [
        m.claim.value for m in world.at("2026-12-01") if not m.claim.scope and m.status is ClaimStatus.ACCEPTED
    ] == []


def test_e1_6_paraphrase_and_independent_corroboration():
    world = World()
    world.say(
        "2026-11-03",
        "SYNTHETIC trusted log: Server A uses Python 3.12.",
        claim("Server A", VERSION, "3.12", valid_from=day("2026-11-03")),
        kind="LOG",
    )
    before = world.memory(world.at("2026-11-03"), "3.12")
    change = world.say(
        "2026-11-04",
        "SYNTHETIC wiki page: srv-a runs Py3.12.",
        claim("srv-a", VERSION, "Py3.12", subject_aliases=["Server A"], valid_from=day("2026-11-04")),
        declared_trust="TRUSTED",
    )
    assert decisions(change) == [("CORROBORATE", "INDEPENDENT_SUPPORT_ADDED")]
    after = world.memory(world.at("2026-11-04"), "3.12")
    assert (before.confidence, after.confidence) == (Confidence.MEDIUM, Confidence.HIGH)
    assert len(world.claims()) == 1 and after.claim.id == before.claim.id
    assert after.version.valid_from == day("2026-11-03")
    assert len(after.version.evidence_ids) == 2
    assert [s.independent for s in world.state.supports] == [True, True]
    alias = world.say(
        "2026-11-05", "SYNTHETIC note: srv_a is on 3.12.", claim("SRV_A", VERSION, "v3.12"), kind="AGENT_OBSERVATION"
    )
    assert alias.new_claims == ()  # the alias is now known


def dependent_world(*, rolled_back: bool = False) -> tuple[World, list]:
    world = World()
    jan_document(world, "2026-09-01")
    on_prod = [depends("Server A", VERSION, environment="production")]
    world.say(
        "2026-09-02",
        "SYNTHETIC build notes: the numpy wheel is cp310, cron uses python3.10, the report job runs after cron.",
        claim("numpy wheel", "abi tag", "cp310", valid_from=day("2026-01-01"), depends_on=on_prod),
        claim("nightly cron", "shebang", "python3.10", valid_from=day("2026-01-01"), depends_on=on_prod),
        claim(
            "report job",
            "trigger",
            "after nightly cron",
            valid_from=day("2026-01-01"),
            depends_on=[depends("nightly cron", "shebang")],
        ),
    )
    dependents = [world.claims(v)[0] for v in ("cp310", "python3.10", "after nightly cron")]
    return world, dependents


def test_e1_7_transitive_dependency_cascade():
    world, dependents = dependent_world()
    assert world.values("2026-10-01") == ["3.10", "after nightly cron", "cp310", "python3.10"]

    change = nov_migration(world)
    # Marked in the same ChangeSet as the change itself, so nothing stale is ever served as accepted.
    marked = {v.claim_id for v in change.new_versions if v.status is ClaimStatus.NEEDS_REVIEW}
    assert marked == {c.id for c in dependents}
    outcomes = [e for e in change.events if e.type is EventType.REEVALUATED][0].payload["outcomes"]
    assert outcomes == {str(c.id): "REEVAL_STILL_NEEDS_REVIEW" for c in dependents}
    assert [d.action for d in change.decisions if d.candidate_index is None] == [ResolutionAction.QUARANTINE] * 3

    now = world.at("2026-11-10")
    for item in dependents:
        memory = world.memory(now, item.value)
        assert memory.status is ClaimStatus.NEEDS_REVIEW
        assert "depends on no longer holds" in memory.version.explanation  # a caveat, not "broken"
    assert world.values("2026-11-10") == ["3.12"]
    # History is unchanged and nothing was deleted.
    assert world.values("2026-03-01", "2026-11-10", status=ClaimStatus.HISTORICAL) == [
        "3.10",
        "after nightly cron",
        "cp310",
        "python3.10",
    ]
    assert world.values("2026-10-01", "2026-11-02") == ["3.10", "after nightly cron", "cp310", "python3.10"]
    assert len(world.claims()) == 5


def test_e1_7_rollback_reconfirms_dependents_on_surviving_evidence():
    world, dependents = dependent_world()
    nov_migration(world)
    change = rollback(world)
    outcomes = [e for e in change.events if e.type is EventType.REEVALUATED][0].payload["outcomes"]
    assert outcomes == {str(c.id): "REEVAL_RECONFIRMED" for c in dependents}
    assert world.values("2026-12-02") == ["3.10", "after nightly cron", "cp310", "python3.10"]
    assert world.values("2026-11-15", "2026-12-02", status=ClaimStatus.NEEDS_REVIEW) == [
        "after nightly cron",
        "cp310",
        "python3.10",
    ]


def test_e1_7_dependency_cycles_terminate():
    world, dependents = dependent_world()
    wheel = dependents[0]
    # The wheel also feeds back into the report job: wheel -> job -> cron -> runtime, and job <-> wheel.
    world.say(
        "2026-09-03",
        "SYNTHETIC note: the numpy wheel is cp310 and is rebuilt by the report job; the job also needs the wheel.",
        claim("numpy wheel", "abi tag", "cp310", depends_on=[depends("report job", "trigger")]),
        claim("report job", "trigger", "after nightly cron", depends_on=[depends("numpy wheel", "abi tag")]),
    )
    assert wheel.value in world.values("2026-10-01")  # a healthy cycle stays accepted
    change = nov_migration(world)
    outcomes = [e for e in change.events if e.type is EventType.REEVALUATED][0].payload["outcomes"]
    assert len(outcomes) == 3  # each claim evaluated once
    assert world.values("2026-11-10") == ["3.12"]


def test_dependency_cycle_between_two_claims_follows_an_external_premise():
    world = World()
    world.say(
        "2026-09-01", "SYNTHETIC: base setting is on.", claim("base", "setting", "on", valid_from=day("2026-01-01"))
    )
    world.say(
        "2026-09-02",
        "SYNTHETIC: alpha is ready and beta is ready.",
        claim("alpha", "state", "ready", depends_on=[depends("beta", "state"), depends("base", "setting")]),
        claim("beta", "state", "ready", depends_on=[depends("alpha", "state")]),
    )
    assert world.values("2026-09-03") == ["on", "ready", "ready"]
    world.say(
        "2026-10-01", "SYNTHETIC: base setting is off.", claim("base", "setting", "off", valid_from=day("2026-10-01"))
    )
    assert world.values("2026-10-02") == ["off"]
    assert world.values("2026-10-02", status=ClaimStatus.NEEDS_REVIEW) == ["ready", "ready"]
