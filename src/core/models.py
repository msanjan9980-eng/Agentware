from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Slot(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    start: datetime
    duration_s: int = 3600

    @property
    def duration(self) -> timedelta:
        return timedelta(seconds=self.duration_s)

    def with_duration(self, delta: timedelta) -> Slot:
        return Slot(start=self.start, duration_s=int(delta.total_seconds()))


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["accept", "counter", "decline", "escalate"]
    chosen_slot: Slot | None = None
    counter_start: datetime | None = None
    reason: str = ""
    confidence: float = Field(0.0, ge=0.0, le=1.0)

    @classmethod
    def escalate(cls, reason: str) -> Decision:
        return cls(action="escalate", reason=reason, confidence=1.0)
