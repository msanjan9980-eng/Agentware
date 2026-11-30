from __future__ import annotations

import json
import sqlite3

from ..io.relay import RelayLike
from ..obs.log import log
from ..store.repo import mark_sent, pending_outbox


async def drain_outbox(conn: sqlite3.Connection, relay: RelayLike) -> int:
    sent = 0
    for row in pending_outbox(conn):
        payload = json.loads(row["payload"])
        path = payload.pop("_path", "/messages")
        try:
            await relay.post(path, payload, idempotency_key=row["message_id"])
        except Exception as e:
            log.warning("outbox_send_failed", outbox_id=row["id"], error=str(e))
            continue
        mark_sent(conn, row["id"])
        sent += 1
    return sent
