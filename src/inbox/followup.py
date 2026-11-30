from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime, timedelta

from ..obs.log import log
from ..store.repo import record_and_enqueue, tx


def sweep_stale(conn: sqlite3.Connection, hours: float = 48.0, max_rounds: int = 3) -> int:
    threshold = (datetime.now(UTC) - timedelta(hours=hours)).isoformat()
    rows = conn.execute(
        "SELECT id, counterpart, state, rounds FROM negotiations "
        "WHERE state = 'awaiting_reply' AND updated_at < ?",
        (threshold,),
    ).fetchall()

    nudged = 0
    for r in rows:
        next_round = int(r["rounds"]) + 1
        if next_round > max_rounds:
            body = f"Following up (round {next_round}). Escalating."
            new_state = "escalated"
        else:
            body = f"Following up: are you still interested? (round {next_round})"
            new_state = "awaiting_reply"

        record_and_enqueue(
            conn,
            r["id"],
            str(uuid.uuid4()),
            {"thread": r["id"], "to": r["counterpart"], "body": body, "_path": "/messages"},
            prev_state=r["state"],
            new_state=new_state,
            event="followup_nudge",
        )
        with tx(conn):
            conn.execute(
                "UPDATE negotiations SET rounds = ? WHERE id = ?",
                (next_round, r["id"]),
            )
        log.info("followup_nudged", neg=r["id"], round=next_round)
        nudged += 1
    return nudged
