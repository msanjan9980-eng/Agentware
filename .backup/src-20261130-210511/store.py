import json
import os
from datetime import datetime
from typing import Dict, List, Optional

STORE_FILE = "agent_state.json"
AUDIT_LOG_FILE = "traces/agent_run.log"

def load_state() -> Dict:
    """Load the agent state from JSON."""
    if not os.path.exists(STORE_FILE):
        return {
            "sent_message_ids": [],
            "active_negotiations": {},
            "escalations": []
        }
    with open(STORE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_state(state: Dict) -> None:
    """Save the agent state to JSON."""
    with open(STORE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def has_message_been_sent(message_id: str) -> bool:
    """Check if a PigeonRelay message has already been sent (idempotency)."""
    state = load_state()
    return message_id in state.get("sent_message_ids", [])

def mark_message_as_sent(message_id: str) -> None:
    """Mark a message as sent to prevent duplicates."""
    state = load_state()
    if message_id not in state["sent_message_ids"]:
        state["sent_message_ids"].append(message_id)
        save_state(state)

def get_negotiation_state(thread_id: str) -> Optional[Dict]:
    """Get the current state of a negotiation thread."""
    state = load_state()
    return state.get("active_negotiations", {}).get(thread_id)

def update_negotiation_state(thread_id: str, round_num: int, status: str, details: Dict) -> None:
    """Update the state of a negotiation thread."""
    state = load_state()
    if "active_negotiations" not in state:
        state["active_negotiations"] = {}
    
    state["active_negotiations"][thread_id] = {
        "thread_id": thread_id,
        "round": round_num,
        "status": status,
        "last_updated": datetime.utcnow().isoformat() + "Z",
        "details": details
    }
    save_state(state)

def log_escalation(thread_id: str, reason: str) -> None:
    """Log an escalation when negotiation fails or is unclear."""
    state = load_state()
    if "escalations" not in state:
        state["escalations"] = []
    
    state["escalations"].append({
        "thread_id": thread_id,
        "reason": reason,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })
    save_state(state)

def audit_log(action: str, message_id: str, outcome: str, details: str = "") -> None:
    """Append an entry to the audit trail log."""
    os.makedirs("traces", exist_ok=True)
    timestamp = datetime.utcnow().isoformat() + "Z"
    log_entry = f"[{timestamp}] ACTION={action} | MSG_ID={message_id} | OUTCOME={outcome} | {details}\n"
    
    with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_entry)
