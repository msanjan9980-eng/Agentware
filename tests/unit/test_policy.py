from datetime import UTC, datetime

from src.core.models import Slot
from src.core.policy import Policy


def _now() -> datetime:
    return datetime(2026, 1, 1, 0, 0, tzinfo=UTC)


def test_rejects_weekend() -> None:
    p = Policy(tz="Asia/Kolkata")
    slot = Slot(start=datetime(2026, 1, 3, 4, 0, tzinfo=UTC), duration_s=3600)
    assert "not a working day" in p.violations(slot, now=_now())


def test_rejects_outside_hours() -> None:
    p = Policy(tz="Asia/Kolkata")
    slot = Slot(start=datetime(2026, 1, 5, 2, 0, tzinfo=UTC), duration_s=1800)
    assert "outside working hours" in p.violations(slot, now=_now())


def test_rejects_naive_dt() -> None:
    p = Policy(tz="UTC")
    slot = Slot(start=datetime(2026, 1, 5, 10, 0), duration_s=1800)
    assert p.violations(slot, now=_now()) == ["slot.start must be timezone-aware"]


def test_accepts_working_hours() -> None:
    p = Policy(tz="Asia/Kolkata")
    slot = Slot(start=datetime(2026, 1, 5, 4, 30, tzinfo=UTC), duration_s=1800)
    assert p.violations(slot, now=_now()) == []


def test_rejects_long_duration() -> None:
    p = Policy(tz="Asia/Kolkata")
    slot = Slot(start=datetime(2026, 1, 5, 4, 30, tzinfo=UTC), duration_s=3600 * 3)
    assert "duration too long" in p.violations(slot, now=_now())


def test_rejects_no_notice() -> None:
    p = Policy(tz="Asia/Kolkata")
    now = datetime(2026, 1, 5, 4, 0, tzinfo=UTC)
    slot = Slot(start=datetime(2026, 1, 5, 5, 0, tzinfo=UTC), duration_s=1800)
    assert "inside minimum-notice window" in p.violations(slot, now=now)
