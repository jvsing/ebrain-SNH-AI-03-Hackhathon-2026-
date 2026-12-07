"""The owner's own decision on the website settles a conflict until newer evidence appears."""

from engine_world import World, claim

from ebrain.contracts.vocabulary import ClaimStatus, ForgetTargetKind

ACCEPTED, DISPUTED, QUARANTINED, REJECTED = (
    ClaimStatus.ACCEPTED,
    ClaimStatus.DISPUTED,
    ClaimStatus.QUARANTINED,
    ClaimStatus.REJECTED,
)


def keeps(value: str, **extra: object) -> dict:
    return claim("app", "retention", value, **extra)


def statuses(world: World, at: str = "2026-12-01") -> dict[str, ClaimStatus]:
    return {m.claim.value: m.status for m in world.at(at)}


def dispute(**extra: object) -> World:
    world = World()
    for day, value in enumerate(["7 days", "11 days", "30 days"], start=1):
        world.say(f"2026-11-0{day}", f"retention is {value}", keeps(value, **extra))
    return world


def decide(world: World, value: str, at: str = "2026-11-20", number: int = 1, **extra: object):
    origin = f"ebrain:decision:{number:032d}"
    content = f"I decided {value} (decision {number})"
    return world.say(at, content, keeps(value, **extra), kind="USER_STATEMENT", origin_ref=origin)


def test_choosing_one_side_of_a_three_way_dispute_sets_the_others_aside():
    world = dispute()
    assert set(statuses(world).values()) == {DISPUTED}
    decide(world, "11 days")
    assert statuses(world) == {"7 days": REJECTED, "11 days": ACCEPTED, "30 days": REJECTED}


def test_an_own_answer_wins_over_every_side():
    world = dispute()
    decide(world, "14 days")
    assert statuses(world) == {"7 days": REJECTED, "11 days": REJECTED, "30 days": REJECTED, "14 days": ACCEPTED}


def test_dated_claims_are_settled_too():
    since = {"valid_from": "2026-10-01T00:00:00+00:00"}
    world = dispute(**since)
    decide(world, "11 days", **since)
    assert statuses(world) == {"7 days": REJECTED, "11 days": ACCEPTED, "30 days": REJECTED}


def test_a_held_claim_can_be_chosen_or_rejected():
    def held() -> World:
        world = World()
        world.say("2026-11-01", "retention is 11 days", keeps("11 days"))
        world.say("2026-11-02", "retention is 30 days", keeps("30 days"), kind="AGENT_OBSERVATION")
        assert statuses(world) == {"11 days": ACCEPTED, "30 days": QUARANTINED}
        return world

    chosen = held()
    decide(chosen, "30 days")
    assert statuses(chosen) == {"11 days": REJECTED, "30 days": ACCEPTED}

    refused = held()
    decide(refused, "30 days", modality="REJECTED")
    assert QUARANTINED not in {m.status for m in refused.at("2026-12-01")}
    assert refused.values("2026-12-01") == ["11 days"]


def test_a_later_decision_replaces_an_earlier_one():
    world = dispute()
    decide(world, "11 days")
    decide(world, "30 days", at="2026-11-21", number=2)
    assert statuses(world) == {"7 days": REJECTED, "11 days": REJECTED, "30 days": ACCEPTED}


def test_newer_evidence_reopens_the_conflict():
    world = dispute()
    decide(world, "11 days")
    world.say("2026-11-25", "the new document says retention is 90 days", keeps("90 days"))
    assert statuses(world)["90 days"] in (DISPUTED, QUARANTINED)


def test_replaced_history_stays_history():
    world = World()
    world.say("2026-11-01", "retention is 5 days", keeps("5 days"))
    world.say("2026-11-02", "retention changed to 7 days", keeps("7 days", change_hint="SUPERSEDES"))
    world.say("2026-11-03", "retention is 11 days", keeps("11 days"))
    decide(world, "11 days")
    assert world.versions_everywhere("5 days") >= {ClaimStatus.HISTORICAL}
    assert world.values("2026-12-01") == ["11 days"]
    assert world.values("2026-12-01", status=REJECTED) == ["7 days"]


def test_forgetting_the_decision_brings_the_dispute_back():
    world = dispute()
    changes = decide(world, "11 days")
    world.forget(ForgetTargetKind.SESSION, changes.events[0].session_id, "2026-11-22")
    assert set(statuses(world).values()) == {DISPUTED}


def test_confirming_an_old_memory_makes_it_current_again():
    world = World()
    world.say("2026-01-01", "retention is 11 days", keeps("11 days"))
    assert statuses(world) == {"11 days": ClaimStatus.NEEDS_REVIEW}
    decide(world, "11 days")
    assert statuses(world) == {"11 days": ACCEPTED}
