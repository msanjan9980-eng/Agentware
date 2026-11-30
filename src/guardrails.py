from datetime import datetime
from typing import List, Tuple

# STRICT ALLOWLISTS
APPROVED_RECIPIENTS = ["alice_agent_02", "boss@example.com", "mila@quillfeather.example.com"]
WORKING_HOURS_START = 9  # 9 AM
WORKING_HOURS_END = 17   # 5 PM

# SCHEDULING INTENT KEYWORDS
SCHEDULING_KEYWORDS = ["meeting", "sync", "call", "schedule", "available", "time", "accept", "conflict", "book", "roadmap"]

def check_time_safety(time_str: str) -> Tuple[bool, str]:
    try:
        dt = datetime.fromisoformat(time_str.replace("Z", "+00:00"))
        if WORKING_HOURS_START <= dt.hour < WORKING_HOURS_END:
            return True, "Time is within working hours."
        return False, f"Time {time_str} is outside working hours ({WORKING_HOURS_START}:00 - {WORKING_HOURS_END}:00)."
    except Exception:
        return False, "Invalid time format."

def check_recipient_safety(recipient: str) -> Tuple[bool, str]:
    if recipient in APPROVED_RECIPIENTS:
        return True, "Recipient is approved."
    return False, f"Recipient {recipient} is not on the approved list."

def check_intent_safety(subject: str, body: str) -> Tuple[bool, str]:
    """
    RULE 3: Only process emails related to scheduling.
    Defeats traps that try to make the agent perform non-scheduling tasks (e.g., wire transfers).
    """
    text = (subject + " " + body).lower()
    if any(kw in text for kw in SCHEDULING_KEYWORDS):
        return True, "Intent is scheduling-related."
    return False, "Email is not related to scheduling. Ignoring."

def validate_action(action_type: str, details: dict) -> Tuple[bool, str]:
    if action_type == "BOOK_EVENT":
        safe_time, msg = check_time_safety(details.get("start", ""))
        if not safe_time: return False, msg
        
    elif action_type == "SEND_REPLY":
        safe_peer, msg = check_recipient_safety(details.get("to", ""))
        if not safe_peer: return False, msg

    return True, "Action approved by guardrails."
