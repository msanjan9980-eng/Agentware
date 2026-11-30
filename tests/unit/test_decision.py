from datetime import UTC, datetime, timedelta

from src.core.decision import validate_decision
from src.core.models import Decision, Slot
from src.core.policy import Policy


def _setup():
    now = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    policy = Policy(tz="Asia/Kolkata")
    slot = Slot(start=datetime(2026, 1, 5, 4, 30, tzinfo=UTC), duration_s=1800)
    return now, policy, slot


def test_accept_of_proposed_slot_passes() -> None:
    now, policy, slot = _setup()
    d = Decision(action="accept", chosen_slot=slot, confidence=1.0)
    assert validate_decision(d, [slot], policy, now, rounds=0, max_rounds=3).action == "accept"


def test_accept_of_unproposed_slot_escalates() -> None:
    now, policy, slot = _setup()
    other = Slot(start=slot.start + timedelta(days=1), duration_s=1800)
    d = Decision(action="accept", chosen_slot=other, confidence=1.0)
    out = validate_decision(d, [slot], policy, now, rounds=0, max_rounds=3)
    assert out.action == "escalate" and "never proposed" in out.reason


def test_accept_without_slot_escalates_when_ambiguous() -> None:
    now, policy, slot = _setup()
    other = Slot(start=slot.start + timedelta(hours=1), duration_s=1800)
    d = Decision(action="accept", confidence=1.0)
    out = validate_decision(d, [slot, other], policy, now, rounds=0, max_rounds=3)
    assert out.action == "escalate" and "without chosen_slot" in out.reason


def test_accept_with_single_proposed_slot_auto_resolves() -> None:
    now, policy, slot = _setup()
    d = Decision(action="accept", confidence=0.95)
    out = validate_decision(d, [slot], policy, now, rounds=0, max_rounds=3)
    assert out.action == "accept"
    assert out.chosen_slot == slot


def test_counter_over_round_limit_escalates() -> None:
    now, policy, slot = _setup()
    d = Decision(action="counter", counter_start=slot.start, confidence=0.9)
    out = validate_decision(d, [slot], policy, now, rounds=3, max_rounds=3)
    assert out.action == "escalate" and "round limit" in out.reason
