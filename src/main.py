from __future__ import annotations

import asyncio
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
from openai import AsyncOpenAI

from .config import get_settings
from .core.policy import Policy
from .obs.log import configure_logging, log
from .runtime.loop import negotiate
from .runtime.stop import StopToken
from .store.repo import open_db

if TYPE_CHECKING:
    from .io.relay import RelayLike


async def amain() -> None:
    trace_dir = Path("traces")
    trace_dir.mkdir(exist_ok=True)
    trace_file = trace_dir / f"run-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}.log"
    configure_logging(trace_file)
    log.info("trace_file", path=str(trace_file))

    settings = get_settings()
    stop = StopToken()
    conn: sqlite3.Connection = open_db(settings.db_path)
    policy = Policy(tz="Asia/Kolkata")

    llm = None
    if settings.openai_api_key:
        k = settings.openai_api_key.get_secret_value()
        if k and k != "replace_me":
            llm = AsyncOpenAI(api_key=k)

    if settings.relay_mode == "mock":
        from .io.mock_relay import MockRelay, seed_demo_if_empty

        mock = MockRelay()
        seed_demo_if_empty(conn, mock, settings)
        relay: RelayLike = mock
        log.info(
            "relay_mode",
            mode="mock",
            llm=llm is not None,
            timeout=settings.demo_stop_after_seconds,
        )
        coro = negotiate(conn, relay, llm, settings, policy, stop)
        if settings.demo_stop_after_seconds > 0:
            try:
                await asyncio.wait_for(coro, timeout=settings.demo_stop_after_seconds)
            except TimeoutError:
                log.info("demo_finished", after_s=settings.demo_stop_after_seconds)
    else:
        from .io.relay import RelayClient

        async with httpx.AsyncClient() as http:
            live: RelayLike = RelayClient(
                http, settings.relay_base_url, settings.relay_api_key.get_secret_value()
            )
            log.info("relay_mode", mode="live", llm=llm is not None)
            await negotiate(conn, live, llm, settings, policy, stop)


def main() -> None:
    try:
        asyncio.run(amain())
    except SystemExit:
        log.info("stopped")


if __name__ == "__main__":
    main()
