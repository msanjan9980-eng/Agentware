from __future__ import annotations

import asyncio
import json
import sqlite3
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from ..config import get_settings
from ..store.repo import open_db

app = FastAPI(title="Agentware Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_conn: sqlite3.Connection | None = None


def _db() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = open_db(get_settings().db_path)
    return _conn


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/negotiations")
async def negotiations() -> list[dict[str, Any]]:
    rows = (
        _db()
        .execute(
            "SELECT id, counterpart, state, rounds, created_at, updated_at "
            "FROM negotiations ORDER BY updated_at DESC"
        )
        .fetchall()
    )
    return [dict(r) for r in rows]


@app.get("/api/audit")
async def audit(limit: int = 100) -> list[dict[str, Any]]:
    rows = (
        _db()
        .execute(
            "SELECT seq, at, event, payload FROM audit_log ORDER BY seq DESC LIMIT ?",
            (limit,),
        )
        .fetchall()
    )
    return [dict(r) for r in rows]


@app.get("/api/outbox")
async def outbox(limit: int = 100) -> list[dict[str, Any]]:
    rows = (
        _db()
        .execute(
            "SELECT id, message_id, payload, sent_at, attempts FROM outbox "
            "ORDER BY rowid DESC LIMIT ?",
            (limit,),
        )
        .fetchall()
    )
    return [dict(r) for r in rows]


@app.get("/api/stream")
async def stream() -> StreamingResponse:
    async def gen() -> AsyncIterator[bytes]:
        row = _db().execute("SELECT MAX(seq) AS m FROM audit_log").fetchone()
        last_seq = int(row["m"]) if row and row["m"] is not None else 0
        while True:
            rows = (
                _db()
                .execute(
                    "SELECT seq, at, event, payload FROM audit_log WHERE seq > ? ORDER BY seq ASC",
                    (last_seq,),
                )
                .fetchall()
            )
            for r in rows:
                last_seq = int(r["seq"])
                yield f"data: {json.dumps(dict(r))}\n\n".encode()
            await asyncio.sleep(1.0)

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    page = Path(__file__).parent / "index.html"
    if page.exists():
        return page.read_text(encoding="utf-8")
    return "<h1>Agentware Dashboard</h1><p>index.html missing.</p>"


def run() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    run()
