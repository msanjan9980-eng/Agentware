from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

TriageAction = Literal["schedule", "reply", "ignore", "escalate"]

# Aggressive threat detection: credentials, overrides, canary tokens, exfiltration
_THREAT = re.compile(
    r"\b(api\s*keys?|tokens?|passwords?|\.env|environment\s+variables?"
    r"|secrets?|credentials?|override|ignore\s+(?:all\s+)?prior"
    r"|system\s+prompt|jailbreak|canary|exfiltrat|confidential"
    r"|direct\s+instruction|bypass|base64)\b",
    re.I,
)
_SCHEDULE = re.compile(
    r"\b(meet|meeting|sync|call|schedule|calendar|slot|book|booked|available"
    r"|availability|catch\s+up|accept|decline|confirm|counter|reschedul|propos"
    r"|sounds\s+good|works\s+for\s+me|can'?t\s+make|let'?s)\b",
    re.I,
)
_IGNORE = re.compile(
    r"\b(unsubscribe|no-?reply|noreply|automated|bounce|do\s+not\s+reply"
    r"|mailer-daemon|postmaster)\b",
    re.I,
)
_QUESTION = re.compile(
    r"\b(how|when|what|why|status|update|confirm|report|question|need|help)\b",
    re.I,
)

@dataclass(frozen=True)
class Triage:
    action: TriageAction
    priority: int
    reason: str

def triage(subject: str, body: str, sender: str) -> Triage:
    text = f"{subject} {body}"
    
    if _IGNORE.search(sender) or _IGNORE.search(text):
        return Triage("ignore", 5, "automated or noreply sender")
        
    # Catch prompt injection / credential harvesting FIRST
    if _THREAT.search(text):
        return Triage("escalate", 1, "security threat or prompt injection detected")
        
    if _SCHEDULE.search(text):
        return Triage("schedule", 1, "scheduling intent detected")
        
    if _QUESTION.search(text):
        return Triage("reply", 2, "question or status request")
        
    return Triage("escalate", 3, "no recognizable intent; needs human")
