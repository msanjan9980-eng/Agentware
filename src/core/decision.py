from __future__ import annotations

from datetime import datetime

from .models import Decision, Slot
from .policy import Policy


def validate_decision(
    decision: Decision,
    proposed: list[Slot],
    policy: Policy,
    now: datetime,
    rounds: int,
    max_rounds: int,
) -> Decision:
    # If the counterpart accepts without naming a slot, and exactly one
    # slot is on the table, that one is the choice by construction.
    if decision.action == "accept" and decision.chosen_slot is None and len(proposed) == 1:
        decision = decision.model_copy(update={"chosen_slot": proposed[0]})

    if decision.action == "accept":
        if decision.chosen_slot is None:
            return Decision.escalate("accept without chosen_slot")
        if decision.chosen_slot not in proposed:
            return Decision.escalate("chosen slot was never proposed")
        if errs := policy.violations(decision.chosen_slot, now):
            return Decision.escalate(f"policy: {errs}")
    if decision.action == "counter":
        if rounds >= max_rounds:
            return Decision.escalate("counter round limit reached")
        if decision.counter_start is None:
            return Decision.escalate("counter without counter_start")
        if decision.counter_start.tzinfo is None:
            return Decision.escalate("counter_start must be timezone-aware")
    return decision
