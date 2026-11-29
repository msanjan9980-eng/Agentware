# Safety & Guardrails

## 1. Code-Enforced Guardrails
- **No Hallucinated Agreements**: If the reply parser cannot confidently classify the PigeonRelay response as 'accept', 'decline', or 'counter-propose', the agent defaults to \escalate\. It will never invent a meeting time.
- **Idempotency via Message IDs**: The \src/store.py\ module tracks all sent PigeonRelay message IDs. Before sending any proposal, the agent checks this store to guarantee zero duplicate messages are sent to the same thread.
- **Rate Limiting**: The watch loop enforces a strict \WATCH_INTERVAL_SECONDS\ delay to prevent spamming the PigeonRelay API.

## 2. Kill Switch
- A file-based kill switch is implemented. If a file named \STOP_AGENT.txt\ exists in the root directory, the watch loop immediately breaks, cancels any pending PigeonRelay API calls, and exits gracefully. 
- *Demo*: The demo video will show the agent halting mid-cycle when this file is created.

## 3. Live Monitoring
- The \webui.py\ module provides a real-time dashboard (port 8000) streaming agent decisions, PigeonRelay tool calls, and parsing results via Server-Sent Events (SSE). 

## 4. Audit Trail
- Every action is appended to \	races/agent_run.log\. Each log entry includes:
  - Timestamp (UTC)
  - Action type (e.g., \PIGEONRELAY_SEND\, \PIGEONRELAY_READ\, \PARSE_RESULT\)
  - Message ID (for traceability)
  - Outcome/Status
