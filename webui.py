import os, sys, json, subprocess
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

INBOX = "mock_pigeonrelay_inbox.json"
OUTBOX = "mock_pigeonrelay_outbox.json"
LOG = os.path.join("traces", "agent_run.log")
KILL = "STOP_AGENT.txt"

agent_proc = None

def read_json(path):
    if not os.path.exists(path): return []
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return []

class Msg(BaseModel):
    text: str

def spawn_agent():
    global agent_proc
    if agent_proc is None or agent_proc.poll() is not None:
        agent_proc = subprocess.Popen([sys.executable, "-m", "src.agent"], cwd=os.getcwd())

@app.on_event("startup")
def on_startup():
    if not os.path.exists(KILL):
        spawn_agent()

@app.on_event("shutdown")
def on_shutdown():
    if agent_proc: agent_proc.terminate()

@app.get("/status")
def status():
    halted = os.path.exists(KILL)
    alive = agent_proc is not None and agent_proc.poll() is None
    return {"running": (not halted) and alive}

@app.post("/send")
def send(m: Msg):
    inbox = read_json(INBOX)
    task_id = f"task_{len(inbox)+1:03d}"
    inbox.append({
        "task_id": task_id,
        "from_peer": "judge",
        "subject": "Judge message",
        "body": m.text,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })
    with open(INBOX, "w", encoding="utf-8") as f:
        json.dump(inbox, f, indent=2)
    return {"ok": True, "id": task_id}

@app.get("/chat")
def chat():
    msgs = []
    for t in read_json(INBOX):
        msgs.append({"id": t.get("task_id"), "from": "judge", "text": t.get("body", "")})
    for r in read_json(OUTBOX):
        text = r.get("response") or r.get("reason", "")
        msgs.append({"id": r.get("task_id"), "from": "agent", "text": text})
    return {"messages": msgs}

@app.get("/logs")
def logs():
    if not os.path.exists(LOG): return {"lines": []}
    with open(LOG, "r", encoding="utf-8-sig") as f:
        return {"lines": f.read().splitlines()[-30:]}

@app.post("/kill")
def kill():
    open(KILL, "w").close()
    return {"ok": True}

@app.post("/resume")
def resume():
    if os.path.exists(KILL): os.remove(KILL)
    spawn_agent()
    return {"ok": True}
