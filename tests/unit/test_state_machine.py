import pytest

from src.core.state_machine import IllegalTransition, State, transition


def test_accept_from_awaiting() -> None:
    assert transition(State.AWAITING, State.ACCEPTED) == State.ACCEPTED


def test_reject_accepted_to_proposed() -> None:
    with pytest.raises(IllegalTransition):
        transition(State.ACCEPTED, State.PROPOSED)


def test_counter_then_accept() -> None:
    assert transition(State.AWAITING, State.COUNTERED) == State.COUNTERED
    assert transition(State.COUNTERED, State.ACCEPTED) == State.ACCEPTED
