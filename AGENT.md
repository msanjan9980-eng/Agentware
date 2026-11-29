# Agent Architecture: Jarvis

## Track
Inbox & Calendar

## Overview
Jarvis is an autonomous scheduling agent that uses **PigeonRelay** to negotiate calendar conflicts. Instead of relying on traditional email scraping, Jarvis communicates securely with other agents (or human-facing agent interfaces) to propose times, handle counter-offers, and finalize schedules autonomously.

## Tools & Stack
- **Language**: Python 3.10+
- **LLM**: OpenAI GPT-4o (or local model) for parsing natural language counter-offers and generating structured proposals.
- **Communication**: **PigeonRelay** (encrypted agent-to-agent messaging API).
- **State Management**: Local JSON store (src/store.py) for tracking active negotiations, message IDs, and audit logs.
- **UI/Monitoring**: FastAPI with Server-Sent Events (SSE) for live log streaming (webui.py).

## Execution Flow
1. **Trigger**: Internal schedule conflict detected, or external PigeonRelay message received requesting a meeting.
2. **Propose**: Jarvis generates 2-3 available time slots and sends a structured proposal via PigeonRelay to the TARGET_AGENT_ID.
3. **Listen**: Jarvis polls the PigeonRelay inbox for replies tied to the specific negotiation thread/message ID.
4. **Decide**: 
   - *Accept*: Logs agreement, confirms via PigeonRelay, and updates internal calendar state.
   - *Counter-propose*: Parses new times, checks availability, and sends round 2 proposal (max 2 rounds).
   - *Unclear/Decline*: Logs to escalation store, sends a polite handoff message, and halts automation for this thread.
