from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def open_db(path: str) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema)
    return conn


@contextmanager
def tx(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise


def _append_audit(conn: sqlite3.Connection, event: str, payload: dict[str, Any]) -> None:
    row = conn.execute("SELECT hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    prev_hash = row["hash"] if row else ""
    body = json.dumps({"at": _now_iso(), "event": event, "payload": payload}, sort_keys=True)
    h = hashlib.sha256((prev_hash + body).encode("utf-8")).hexdigest()
    conn.execute(
        "INSERT INTO audit_log(at, event, payload, prev_hash, hash) VALUES (?,?,?,?,?)",
        (_now_iso(), event, json.dumps(payload, sort_keys=True), prev_hash, h),
    )


def record_and_enqueue(
    conn: sqlite3.Connection,
    neg_id: str,
    msg_id: str,
    payload: dict[str, Any],
    prev_state: str,
    new_state: str,
    event: str = "state_change",
) -> None:
    with tx(conn):
        conn.execute(
            "UPDATE negotiations SET state=?, updated_at=? WHERE id=?",
            (new_state, _now_iso(), neg_id),
        )
        conn.execute(
            "INSERT OR IGNORE INTO outbox(id, message_id, payload) VALUES (?,?,?)",
            (str(uuid.uuid4()), msg_id, json.dumps(payload)),
        )
        _append_audit(
            conn,
            event,
            {"neg": neg_id, "from": prev_state, "to": new_state, "msg_id": msg_id},
        )


def mark_processed(conn: sqlite3.Connection, message_id: str) -> bool:
    with tx(conn):
        cur = conn.execute(
            "INSERT OR IGNORE INTO processed_messages(message_id, processed_at) VALUES (?,?)",
            (message_id, _now_iso()),
        )
        return cur.rowcount == 1


def pending_outbox(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, message_id, payload FROM outbox WHERE sent_at IS NULL ORDER BY rowid"
    ).fetchall()


def mark_sent(conn: sqlite3.Connection, outbox_id: str) -> None:
    with tx(conn):
        conn.execute(
            "UPDATE outbox SET sent_at=?, attempts=attempts+1 WHERE id=?",
            (_now_iso(), outbox_id),
        )
