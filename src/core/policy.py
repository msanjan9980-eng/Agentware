from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .models import Slot


@dataclass(frozen=True)
class Policy:
    tz: str
    weekdays: frozenset[int] = frozenset({0, 1, 2, 3, 4})
    work_start: time = time(9, 0)
    work_end: time = time(18, 0)
    min_notice: timedelta = timedelta(hours=12)
    max_duration: timedelta = timedelta(hours=2)
    blackout_dates: frozenset[date] = field(default_factory=frozenset)

    def violations(self, slot: Slot, now: datetime) -> list[str]:
        errs: list[str] = []
        if slot.start.tzinfo is None:
            return ["slot.start must be timezone-aware"]
        if now.tzinfo is None:
            return ["now must be timezone-aware"]
        local = slot.start.astimezone(ZoneInfo(self.tz))
        if local.weekday() not in self.weekdays:
            errs.append("not a working day")
        if not (self.work_start <= local.time() < self.work_end):
            errs.append("outside working hours")
        if slot.start - now < self.min_notice:
            errs.append("inside minimum-notice window")
        if slot.duration > self.max_duration:
            errs.append("duration too long")
        if local.date() in self.blackout_dates:
            errs.append("blackout date")
        return errs
