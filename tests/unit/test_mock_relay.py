import json

from src.io.mock_relay import MockRelay


async def test_mock_relay_get_filters(tmp_path) -> None:
    relay = MockRelay(str(tmp_path / "in.json"), str(tmp_path / "out.json"))
    relay.seed_inbox(
        [
            {"id": "m1", "thread": "t1", "to": "me", "body": "hi"},
            {"id": "m2", "thread": "t2", "to": "me", "body": "yo"},
        ]
    )
    r = await relay.get("/messages", {"to": "me", "thread": "t1"})
    assert [m["id"] for m in r["messages"]] == ["m1"]


async def test_mock_relay_post_and_idempotency(tmp_path) -> None:
    outbox_file = tmp_path / "out.json"
    relay = MockRelay(str(tmp_path / "in.json"), str(outbox_file))
    await relay.post("/messages", {"thread": "t1", "body": "ok"}, idempotency_key="k1")
    await relay.post("/messages", {"thread": "t1", "body": "ok"}, idempotency_key="k1")
    out = json.loads(outbox_file.read_text())
    assert len(out) == 1
    assert out[0]["body"] == "ok"
