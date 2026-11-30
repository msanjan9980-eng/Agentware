from __future__ import annotations

import asyncio
import sqlite3
import uuid
from datetime import UTC, datetime
from typing import Any

from openai import AsyncOpenAI

from ..config import Settings
from ..core.decision import validate_decision
from ..core.models import Decision, Slot
from ..core.parser_rules import try_parse
from ..core.policy import Policy
from ..core.state_machine import TERMINAL, State
from ..inbox.followup import sweep_stale
from ..inbox.triage import triage
from ..io.relay import RelayLike
from ..io.mock_relay import MockRelay
from ..llm.decide import llm_decide
from ..obs.log import log
from ..runtime.outbox_sender import drain_outbox
from ..runtime.stop import StopToken
from ..store.repo import mark_processed, record_and_enqueue


async def negotiate(
    conn: sqlite3.Connection,
    relay: RelayLike | None,
    llm: AsyncOpenAI | None,
    settings: Settings,
    policy: Policy,
    stop: StopToken,
) -> None:
    if relay is None:
        relay = MockRelay()
    placeholders = ",".join("?" * len(TERMINAL))
    while True:
        stop.check()
        await drain_outbox(conn, relay)

        if (
            sweep_stale(
                conn,
                hours=settings.followup_nudge_after_hours,
                max_rounds=settings.max_counter_rounds,
            )
            > 0
        ):
            await drain_outbox(conn, relay)

        rows = conn.execute(
            f"SELECT id, counterpart, state, rounds FROM negotiations "
            f"WHERE state NOT IN ({placeholders})",
            tuple(TERMINAL),
        ).fetchall()

        for neg in rows:
            stop.check()
            inbox = await relay.get(
                "/messages", params={"to": settings.my_agent_id, "thread": neg["id"]}
            )
            for msg in inbox.get("messages", []):
                mid = msg["id"]
                if not mark_processed(conn, mid):
                    continue

                res = triage(msg.get("subject", ""), msg.get("body", ""), msg.get("from", ""))
                log.info(
                    "triage",
                    neg=neg["id"],
                    msg=mid,
                    action=res.action,
                    priority=res.priority,
                    reason=res.reason,
                )

                if res.action == "ignore":
                    continue

                if res.action in ("reply", "escalate"):
                    record_and_enqueue(
                        conn,
                        neg["id"],
                        str(uuid.uuid4()),
                        {
                            "thread": neg["id"],
                            "to": msg.get("from"),
                            "body": "Escalating for human review.",
                            "reason": res.reason,
                            "_path": "/messages",
                        },
                        prev_state=neg["state"],
                        new_state="escalated",
                        event="triage_escalate",
                    )
                    continue

                reply = msg.get("body", "")
                now = datetime.now(UTC)
                proposed = [
                    Slot(start=datetime.fromisoformat(s), duration_s=3600)
                    for s in msg.get("proposed_slots", [])
                ]

                decision = try_parse(reply)
                if decision is None and llm is not None:
                    decision = await llm_decide(
                        reply,
                        proposed,
                        llm,
                        settings.llm_model,
                        settings.llm_confidence_threshold,
                    )
                decision = validate_decision(
                    decision or Decision.escalate("no decision"),
                    proposed,
                    policy,
                    now,
                    rounds=neg["rounds"],
                    max_rounds=settings.max_counter_rounds,
                )
                log.info(
                    "decision",
                    neg=neg["id"],
                    msg=mid,
                    action=decision.action,
                    reason=decision.reason,
                    confidence=decision.confidence,
                )
                new_state, payload = _act(decision, msg, neg)
                if new_state:
                    payload["_path"] = "/messages"
                    record_and_enqueue(
                        conn,
                        neg["id"],
                        str(uuid.uuid4()),
                        payload,
                        prev_state=neg["state"],
                        new_state=new_state,
                    )

        await asyncio.sleep(settings.poll_interval_s)


def _act(
    decision: Decision, msg: dict[str, Any], neg: sqlite3.Row
) -> tuple[str | None, dict[str, Any]]:
    to = msg.get("from")
    if decision.action == "accept":
        return State.ACCEPTED, {
            "thread": neg["id"],
            "to": to,
            "body": "Accepted.",
            "chosen_slot": (
                decision.chosen_slot.start.isoformat() if decision.chosen_slot else None
            ),
        }
    if decision.action == "counter":
        return State.COUNTERED, {
            "thread": neg["id"],
            "to": to,
            "body": "Counter-proposal.",
            "proposed_slots": (
                [decision.counter_start.isoformat()] if decision.counter_start else []
            ),
        }
    if decision.action == "decline":
        return State.DECLINED, {
            "thread": neg["id"],
            "to": to,
            "body": "Declined.",
            "reason": decision.reason,
        }
    if decision.action == "escalate":
        return State.ESCALATED, {
            "thread": neg["id"],
            "to": to,
            "body": "Escalating.",
            "reason": decision.reason,
        }
    return None, {}
