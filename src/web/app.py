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
    raw_email: str

def get_db():
    return open_db(get_settings().db_path)

agent_task = None
stop_token = StopToken()

async def start_agent_loop():
    global agent_task, stop_token
    if agent_task and not agent_task.done():
        return
    if Path("STOP_AGENT.txt").exists():
        Path("STOP_AGENT.txt").unlink()
    stop_token = StopToken()
    conn = get_db()
    policy = Policy(tz="Asia/Kolkata")
    settings = get_settings()
    agent_task = asyncio.create_task(
        negotiate(conn, None, None, settings, policy, stop_token)
    )

def stop_agent_loop():
    global agent_task
    stop_token._event.set()
    Path("STOP_AGENT.txt").touch()
    if agent_task and not agent_task.done():
        agent_task.cancel()
    agent_task = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(None)
    await start_agent_loop()
    yield
    stop_agent_loop()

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
    from datetime import datetime, UTC
    import email
    from email import policy
    import re
    import uuid

    # Parse the raw email string
    msg = email.message_from_string(req.raw_email, policy=policy.default)
    sender = msg.get("From", "unknown@example.com")
    subject = msg.get("Subject", "")
    
    # Extract body (plain text preference)
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body = str(part.get_content())
                break
    else:
        body = str(msg.get_content())

    # Find any ISO timestamps in the body to use as proposed slots
    iso_regex = r"\b(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2}))\b"
    matches = re.findall(iso_regex, body)
    proposed_slots = list(set(matches))

    now = datetime.now(UTC)
    thread_id = f"thread-{uuid.uuid4().hex[:6]}"
    
    conn = get_db()
    with tx(conn):
        conn.execute("INSERT INTO negotiations(id, counterpart, state, rounds, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (thread_id, sender, "awaiting_reply", 1, now.isoformat(), now.isoformat()))
    
    relay = MockRelay()
    existing = json.loads(Path("mock_pigeonrelay_inbox.json").read_text()) if Path("mock_pigeonrelay_inbox.json").exists() else []
    
    msg_data = {
        "id": f"msg-{uuid.uuid4().hex[:8]}",
        "thread": thread_id,
        "from": sender,
        "to": "agent-me",
        "subject": subject,
        "body": body,
        "proposed_slots": proposed_slots, # Will be empty if no time provided
        "received_at": now.isoformat()
    }
    existing.append(msg_data)
    relay.seed_inbox(existing)
    return {"status": "success", "thread_id": thread_id}

@app.post("/api/kill")
async def kill_switch():
    stop_agent_loop()
    return {"status": "stopped", "is_running": False}

@app.post("/api/start")
async def start_switch():
    await start_agent_loop()
    return {"status": "started", "is_running": True}

@app.get("/api/status")
async def status():
    is_running = agent_task is not None and not agent_task.done()
    return {"is_running": is_running}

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
