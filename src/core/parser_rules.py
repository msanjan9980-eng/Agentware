from __future__ import annotations

import re
from datetime import datetime

from .models import Decision

_ACCEPT = re.compile(r"\b(accept|works for me|confirmed|sounds good|yes,?\s*let'?s)\b", re.I)
_DECLINE = re.compile(r"\b(decline|can'?t make|cancel)\b", re.I)
_ISO = re.compile(r"\b(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2}))\b")


def try_parse(reply: str) -> Decision | None:
    accept = _ACCEPT.search(reply) is not None
    decline = _DECLINE.search(reply) is not None
    if accept and not decline:
        return Decision(action="accept", confidence=0.95, reason="rule:accept")
    if decline and not accept:
        return Decision(action="decline", confidence=0.95, reason="rule:decline")
    m = _ISO.search(reply)
    if m:
        try:
            dt = datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
            return Decision(
                action="counter",
                counter_start=dt,
                confidence=0.8,
                reason="rule:iso_time",
            )
        except ValueError:
            pass
    return None
