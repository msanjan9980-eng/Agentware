from __future__ import annotations

import asyncio
import contextlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from src.config import Settings
from src.core.policy import Policy
from src.io.mock_relay import MockRelay
from src.runtime.loop import negotiate
from src.runtime.stop import StopToken
from src.store.repo import open_db, tx


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        relay_mode="mock",
        relay_api_key="test",
        my_agent_id="me",
        db_path=str(tmp_path / "db.sqlite"),
        poll_interval_s=0.01,
        demo_stop_after_seconds=0,
        _env_file=None,
    )


def _next_work_slot() -> datetime:
    now = datetime.now(UTC)
    days_ahead = (7 - now.weekday()) % 7 or 7
    return (now + timedelta(days=days_ahead)).replace(hour=4, minute=30, second=0, microsecond=0)


async def _run_briefly(coro, seconds: float = 0.4) -> None:
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(coro, timeout=seconds)


def _seed(conn, thread: str, slot: datetime, msg_id: str, body: str) -> None:
    now = datetime.now(UTC).isoformat()
    with tx(conn):
        conn.execute(
            "INSERT INTO negotiations(id, counterpart, state, rounds, "
            "created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (thread, "agent-alice", "awaiting_reply", 1, now, now),
        )


async def test_full_negotiate_accept(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    conn = open_db(settings.db_path)
    relay = MockRelay(str(tmp_path / "inbox.json"), str(tmp_path / "outbox.json"))
    stop = StopToken(flag_file=str(tmp_path / "STOP"))
    policy = Policy(tz="Asia/Kolkata")

    slot = _next_work_slot()
    thread = f"t-{uuid.uuid4().hex[:8]}"
    msg_id = f"m-{uuid.uuid4().hex[:8]}"
    _seed(conn, thread, slot, msg_id, "Sounds good, see you then.")
    relay.seed_inbox(
        [
            {
                "id": msg_id,
                "thread": thread,
                "from": "agent-alice",
                "to": "me",
                "body": "Sounds good, see you then.",
                "proposed_slots": [slot.isoformat()],
                "received_at": datetime.now(UTC).isoformat(),
            }
        ]
    )

    await _run_briefly(negotiate(conn, relay, None, settings, policy, stop))

    state = conn.execute("SELECT state FROM negotiations WHERE id = ?", (thread,)).fetchone()[
        "state"
    ]
    assert state == "accepted"

    sent = conn.execute("SELECT payload FROM outbox WHERE sent_at IS NOT NULL").fetchall()
    assert len(sent) == 1
    payload = json.loads(sent[0]["payload"])
    assert payload["body"] == "Accepted."
    assert payload["chosen_slot"] == slot.isoformat()

    assert conn.execute("SELECT COUNT(*) AS n FROM audit_log").fetchone()["n"] >= 1


async def test_idempotent_replay_no_duplicate_send(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    conn = open_db(settings.db_path)
    relay = MockRelay(str(tmp_path / "inbox.json"), str(tmp_path / "outbox.json"))
    stop = StopToken(flag_file=str(tmp_path / "STOP"))
    policy = Policy(tz="Asia/Kolkata")

    slot = _next_work_slot()
    thread = f"t-{uuid.uuid4().hex[:8]}"
    msg_id = f"m-{uuid.uuid4().hex[:8]}"
    _seed(conn, thread, slot, msg_id, "Sounds good.")
    relay.seed_inbox(
        [
            {
                "id": msg_id,
                "thread": thread,
                "from": "agent-alice",
                "to": "me",
                "body": "Sounds good.",
                "proposed_slots": [slot.isoformat()],
                "received_at": datetime.now(UTC).isoformat(),
            }
        ]
    )

    await _run_briefly(negotiate(conn, relay, None, settings, policy, stop), 0.4)
    await _run_briefly(negotiate(conn, relay, None, settings, policy, stop), 0.4)

    outbox_count = conn.execute("SELECT COUNT(*) AS n FROM outbox").fetchone()["n"]
    processed = conn.execute("SELECT COUNT(*) AS n FROM processed_messages").fetchone()["n"]
    assert outbox_count == 1
    assert processed == 1


async def test_ambiguous_accept_escalates(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    conn = open_db(settings.db_path)
    relay = MockRelay(str(tmp_path / "inbox.json"), str(tmp_path / "outbox.json"))
    stop = StopToken(flag_file=str(tmp_path / "STOP"))
    policy = Policy(tz="Asia/Kolkata")

    a = _next_work_slot()
    b = a + timedelta(hours=1)
    thread = f"t-{uuid.uuid4().hex[:8]}"
    msg_id = f"m-{uuid.uuid4().hex[:8]}"
    _seed(conn, thread, a, msg_id, "Sounds good.")
    relay.seed_inbox(
        [
            {
                "id": msg_id,
                "thread": thread,
                "from": "agent-alice",
                "to": "me",
                "body": "Sounds good.",
                "proposed_slots": [a.isoformat(), b.isoformat()],
                "received_at": datetime.now(UTC).isoformat(),
            }
        ]
    )

    await _run_briefly(negotiate(conn, relay, None, settings, policy, stop))

    state = conn.execute("SELECT state FROM negotiations WHERE id = ?", (thread,)).fetchone()[
        "state"
    ]
    assert state == "escalated"
