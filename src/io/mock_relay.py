from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from ..config import Settings
from ..obs.log import log
from ..store.repo import tx


class MockRelay:
    def __init__(
        self,
        inbox_path: str = "mock_pigeonrelay_inbox.json",
        outbox_path: str = "mock_pigeonrelay_outbox.json",
    ) -> None:
        self._inbox = Path(inbox_path)
        self._outbox = Path(outbox_path)
        if not self._inbox.exists():
            self._inbox.write_text("[]", encoding="utf-8")
        if not self._outbox.exists():
            self._outbox.write_text("[]", encoding="utf-8")

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        messages = json.loads(self._inbox.read_text(encoding="utf-8"))
        if params:
            for key in ("to", "thread"):
                if params.get(key) is not None:
                    messages = [m for m in messages if m.get(key) == params[key]]
        log.info("mock_relay.get", path=path, count=len(messages))
        return {"messages": messages}

    async def post(
        self, path: str, payload: dict[str, Any], idempotency_key: str, retries: int = 4
    ) -> dict[str, Any]:
        outbox = json.loads(self._outbox.read_text(encoding="utf-8"))
        if any(m.get("idempotency_key") == idempotency_key for m in outbox):
            return {"ok": True, "deduplicated": True}
        record = {
            "id": str(uuid.uuid4()),
            "idempotency_key": idempotency_key,
            "sent_at": datetime.now(UTC).isoformat(),
            "path": path,
            **payload,
        }
        outbox.append(record)
        self._outbox.write_text(json.dumps(outbox, indent=2), encoding="utf-8")
        log.info("mock_relay.post", path=path, thread=payload.get("thread"))
        return {"ok": True, "id": record["id"]}

    def seed_inbox(self, messages: list[dict[str, Any]]) -> None:
        self._inbox.write_text(json.dumps(messages, indent=2), encoding="utf-8")


def seed_demo_if_empty(conn: sqlite3.Connection, relay: MockRelay, settings: Settings) -> None:
    row = conn.execute("SELECT COUNT(*) AS n FROM negotiations").fetchone()
    if row is None or row["n"] > 0:
        return

    now = datetime.now(UTC)
    slot = (now + timedelta(days=((7 - now.weekday()) % 7 or 7))).replace(
        hour=4, minute=30, second=0, microsecond=0
    )

    thread_id = f"demo-{uuid.uuid4().hex[:8]}"
    with tx(conn):
        conn.execute(
            "INSERT INTO negotiations(id, counterpart, state, rounds, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (thread_id, "agent-alice", "awaiting_reply", 1, now.isoformat(), now.isoformat()),
        )
    fresh_msg = {
        "id": f"msg-{uuid.uuid4().hex[:8]}",
        "thread": thread_id,
        "from": "agent-alice",
        "to": settings.my_agent_id,
        "body": "Sounds good, see you then.",
        "proposed_slots": [slot.isoformat()],
        "received_at": now.isoformat(),
    }

    stale_thread = f"demo-stale-{uuid.uuid4().hex[:6]}"
    old_at = (now - timedelta(hours=72)).isoformat()
    with tx(conn):
        conn.execute(
            "INSERT INTO negotiations(id, counterpart, state, rounds, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (stale_thread, "agent-bob", "awaiting_reply", 1, old_at, old_at),
        )

    relay.seed_inbox([fresh_msg])
    log.info("seeded_demo", thread=thread_id, slot=slot.isoformat())
