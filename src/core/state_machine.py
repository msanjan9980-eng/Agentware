from __future__ import annotations

from enum import StrEnum


class State(StrEnum):
    PROPOSED = "proposed"
    AWAITING = "awaiting_reply"
    COUNTERED = "countered"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    ESCALATED = "escalated"
    EXPIRED = "expired"
    FAILED = "failed"


TERMINAL: frozenset[State] = frozenset(
    {State.ACCEPTED, State.DECLINED, State.ESCALATED, State.EXPIRED, State.FAILED}
)

ALLOWED: dict[State, set[State]] = {
    State.PROPOSED: {State.AWAITING, State.FAILED},
    State.AWAITING: {
        State.COUNTERED,
        State.ACCEPTED,
        State.DECLINED,
        State.EXPIRED,
        State.FAILED,
        State.ESCALATED,
    },
    State.COUNTERED: {
        State.AWAITING,
        State.ACCEPTED,
        State.DECLINED,
        State.ESCALATED,
        State.FAILED,
    },
}


class IllegalTransition(Exception):
    pass


def transition(current: State, nxt: State) -> State:
    if nxt not in ALLOWED.get(current, set()):
        raise IllegalTransition(f"{current} -> {nxt} not allowed")
    return nxt
