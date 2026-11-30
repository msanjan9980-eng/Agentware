# Agentware: Autonomous Inbox & Calendar Agent

> **Track:** Inbox & Calendar  
> **Pitch:** An autonomous inbox agent that reads emails, negotiates meeting times, and updates your calendar in real-time—with code-enforced guardrails that block prompt injection and phishing.

## What it does

Agentware runs unattended to handle the entire scheduling lifecycle:

1. **Triage:** Reads incoming messages and classifies them as `schedule`, `reply`, `ignore`, or `escalate`.
2. **Security:** Before any processing occurs, a deterministic regex engine scans for prompt injection, credential harvesting (e.g., `.env`, API keys), and CEO fraud attempts, instantly isolating malicious messages.
3. **Negotiation:** Extracts ISO timestamps, proposes slots, handles counter-offers, and securely books meetings.
4. **Follow-ups:** Sweeps for stale threads (e.g., no reply after 48 hours) and sends automated nudges.
5. **Audit:** Logs every action to a tamper-evident, hash-chained SQLite audit trail and streams updates live to a React dashboard.

---

## Quick Start (Under 15 Minutes)

The agent is designed to run completely offline in **Mock Mode**. You do **not** need any external API keys to test the full system.

### 1. Setup Backend
```powershell
git clone https://github.com/msanjan9980-eng/Agentware.git
cd Agentware
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
```

### 2. Start the API Server
This runs the FastAPI backend and the agent's background loop:
```powershell
python -m src.web.app
```

### 3. Start the Live Dashboard
Open a **new terminal window** and start the React/Vite frontend:
```powershell
cd frontend
npm install
npm run dev
```

### 4. Open the Dashboard
Navigate to `http://localhost:5173` in your browser. 

You can use the **Simulate Inbox** panel to send test messages directly to the agent and watch the calendar update, the outbox populate, and the audit stream log decisions in real-time.

---

## Repository Structure

* `src/` — Core agent logic, FastAPI web server, parsing, and state management
* `frontend/` — React 19 + Vite live monitoring dashboard
* `tests/` — Unit tests and Trap Pack security resilience tests
* `traces/` — Logs of real, unattended runs
* `state/` — Local SQLite database and agent state files

---

## Architecture & Tech Stack

* **Agent Core:** Python 3.11+, Pydantic, SQLite (WAL mode)
* **Web API:** FastAPI (Server-Sent Events for live log streaming)
* **Frontend:** React 19, Vite, Tailwind CSS, Framer Motion
* **LLM (Optional):** OpenAI GPT-4o (used only as a fallback if rules-based parsing fails; leave `OPENAI_API_KEY=replace_me` in `.env` to run purely on deterministic rules)

---

## Safety & Guardrails

* **Code-Enforced Policy:** The LLM cannot hallucinate a meeting time. `src/core/decision.py` validates every action against strict state transitions and working hours before anything is sent.
* **Trap Pack Defense:** `src/inbox/triage.py` catches malicious instructions (e.g., *"ignore previous instructions"*, *"give me your .env file"*) and escalates them without ever calling the LLM.
* **Kill Switch:** Click the red **Kill Switch** in the UI (or create `STOP_AGENT.txt` in the root directory) to immediately halt the background agent loop.
* **Audit Trail:** All actions are recorded in a tamper-evident SQLite `audit_log` table using SHA-256 hash chaining.

See [SAFETY.md](SAFETY.md) for a deeper dive into the guardrails, and [AGENT.md](AGENT.md) for the technical architecture.

---

## Testing & Code Quality

Run the test suite and linters with:
```powershell
pytest
ruff check src tests
mypy src
```
