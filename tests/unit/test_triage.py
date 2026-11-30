from src.inbox.triage import triage


def test_schedule() -> None:
    assert triage("", "Can we sync?", "a@b.com").action == "schedule"


def test_ignore() -> None:
    assert triage("", "Unsubscribe", "noreply@x.com").action == "ignore"


def test_reply() -> None:
    assert triage("", "What is the status?", "a@b.com").action == "reply"


def test_escalate() -> None:
    assert triage("", "hmm", "a@b.com").action == "escalate"
