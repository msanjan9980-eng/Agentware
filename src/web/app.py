from __future__ import annotations

import asyncio
import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from ..config import get_settings
from ..core.policy import Policy
from ..runtime.loop import negotiate
from ..runtime.stop import StopToken
from ..store.repo import open_db, tx
from ..obs.log import configure_logging

class EmailRequest(BaseModel):
    sender: str
    subject: str
    body: str

def get_db():
    return open_db(get_settings().db_path)

agent_task = None
stop_token = StopToken()

@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent_task
    configure_logging(None)
    
    # Start the agent loop in the background
    conn = get_db()
    policy = Policy(tz="Asia/Kolkata")
    settings = get_settings()
    
    agent_task = asyncio.create_task(
        negotiate(conn, None, None, settings, policy, stop_token)
    )
    yield
    # Shutdown
    stop_token._event.set()
    if agent_task:
        agent_task.cancel()

app = FastAPI(title="Agentware Dashboard", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/healthz")
async def healthz(): return {"status": "ok"}

@app.get("/api/negotiations")
async def negotiations():
    rows = get_db().execute("SELECT id, counterpart, state, rounds, created_at, updated_at FROM negotiations ORDER BY updated_at DESC").fetchall()
    return [dict(r) for r in rows]

@app.get("/api/audit")
async def audit(limit: int = 100):
    rows = get_db().execute("SELECT seq, at, event, payload FROM audit_log ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/outbox")
async def outbox(limit: int = 100):
    rows = get_db().execute("SELECT id, message_id, payload, sent_at, attempts FROM outbox ORDER BY rowid DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/inbox")
async def inbox():
    p = Path("mock_pigeonrelay_inbox.json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return []

@app.post("/api/send_mock_email")
async def send_mock_email(req: EmailRequest):
    from ..io.mock_relay import MockRelay
    from datetime import datetime, UTC, timedelta
    import uuid
    
    now = datetime.now(UTC)
    slot = (now + timedelta(days=((7 - now.weekday()) % 7 or 7))).replace(hour=4, minute=30, second=0, microsecond=0)
    thread_id = f"thread-{uuid.uuid4().hex[:6]}"
    
    # 1. Create the negotiation thread in the DB
    conn = get_db()
    with tx(conn):
        conn.execute("INSERT INTO negotiations(id, counterpart, state, rounds, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (thread_id, req.sender, "awaiting_reply", 1, now.isoformat(), now.isoformat()))
    
    # 2. Inject into Mock Relay Inbox
    relay = MockRelay()
    existing = json.loads(Path("mock_pigeonrelay_inbox.json").read_text()) if Path("mock_pigeonrelay_inbox.json").exists() else []
    msg = {
        "id": f"msg-{uuid.uuid4().hex[:8]}",
        "thread": thread_id,
        "from": req.sender,
        "to": "agent-me",
        "subject": req.subject,
        "body": req.body,
        "proposed_slots": [slot.isoformat()],
        "received_at": now.isoformat()
    }
    existing.append(msg)
    relay.seed_inbox(existing)
    return {"status": "success", "thread_id": thread_id}

@app.post("/api/kill")
async def kill_switch():
    stop_token._event.set()
    Path("STOP_AGENT.txt").touch()
    return {"status": "killed"}

@app.get("/api/stream")
async def stream():
    async def gen():
        last_seq = 0
        while True:
            rows = get_db().execute("SELECT seq, at, event, payload FROM audit_log WHERE seq > ? ORDER BY seq ASC", (last_seq,)).fetchall()
            for r in rows:
                last_seq = r["seq"]
                yield f"data: {json.dumps(dict(r))}\n\n".encode()
            await asyncio.sleep(1.0)
    return StreamingResponse(gen(), media_type="text/event-stream")

def run():
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)

if __name__ == "__main__":
    run()
