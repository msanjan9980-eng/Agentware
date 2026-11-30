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
    """File-backed stand-in for PigeonRelay. Same interface, no network, no keys."""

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
        messages: list[dict[str, Any]] = json.loads(self._inbox.read_text(encoding="utf-8"))
        if params:
            for key in ("to", "thread"):
                value = params.get(key)
                if value is not None:
                    messages = [m for m in messages if m.get(key) == value]
        log.info("mock_relay.get", path=path, count=len(messages))
        return {"messages": messages}

    async def post(
        self,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str,
        retries: int = 4,
    ) -> dict[str, Any]:
        outbox: list[dict[str, Any]] = json.loads(self._outbox.read_text(encoding="utf-8"))
        if any(m.get("idempotency_key") == idempotency_key for m in outbox):
            log.info("mock_relay.post.dedup", key=idempotency_key)
            return {"ok": True, "deduplicated": True}
        record: dict[str, Any] = {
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
    thread_id = f"demo-{uuid.uuid4().hex[:8]}"
    now = datetime.now(UTC)
    days_ahead = (7 - now.weekday()) % 7 or 7
    slot = (now + timedelta(days=days_ahead)).replace(hour=4, minute=30, second=0, microsecond=0)
    with tx(conn):
        conn.execute(
            "INSERT INTO negotiations(id, counterpart, state, rounds, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (thread_id, "agent-alice", "awaiting_reply", 1, now.isoformat(), now.isoformat()),
        )
    msg: dict[str, Any] = {
        "id": f"msg-{uuid.uuid4().hex[:8]}",
        "thread": thread_id,
        "from": "agent-alice",
        "to": settings.my_agent_id,
        "body": "Sounds good, see you then.",
        "proposed_slots": [slot.isoformat()],
        "received_at": now.isoformat(),
    }
    relay.seed_inbox([msg])
    log.info("seeded_demo", thread=thread_id, slot=slot.isoformat())
