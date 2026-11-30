from __future__ import annotations

import asyncio
import sqlite3
from typing import TYPE_CHECKING

import httpx
from openai import AsyncOpenAI

from .config import Settings, get_settings
from .core.policy import Policy
from .obs.log import log
from .runtime.loop import negotiate
from .runtime.stop import StopToken
from .store.repo import open_db

if TYPE_CHECKING:
    from .io.relay import RelayLike


def _make_llm(settings: Settings) -> AsyncOpenAI | None:
    if not settings.openai_api_key:
        return None
    key = settings.openai_api_key.get_secret_value()
    if not key or key == "replace_me":
        return None
    return AsyncOpenAI(api_key=key)


async def _run(
    conn: sqlite3.Connection,
    relay: RelayLike,
    llm: AsyncOpenAI | None,
    settings: Settings,
    policy: Policy,
    stop: StopToken,
    timeout: float,
) -> None:
    coro = negotiate(conn, relay, llm, settings, policy, stop)
    if timeout and timeout > 0:
        try:
            await asyncio.wait_for(coro, timeout=timeout)
        except TimeoutError:
            log.info("demo_finished", after_s=timeout)
    else:
        await coro


async def amain() -> None:
    settings = get_settings()
    stop = StopToken()
    conn = open_db(settings.db_path)
    policy = Policy(tz="Asia/Kolkata")
    llm = _make_llm(settings)

    if settings.relay_mode == "mock":
        from .io.mock_relay import MockRelay, seed_demo_if_empty

        relay: RelayLike = MockRelay()
        seed_demo_if_empty(conn, relay, settings)  # type: ignore[arg-type]
        log.info(
            "relay_mode",
            mode="mock",
            llm_enabled=llm is not None,
            timeout_s=settings.demo_stop_after_seconds,
        )
        await _run(
            conn,
            relay,
            llm,
            settings,
            policy,
            stop,
            timeout=settings.demo_stop_after_seconds,
        )
    else:
        from .io.relay import RelayClient

        async with httpx.AsyncClient() as http:
            live: RelayLike = RelayClient(
                http,
                settings.relay_base_url,
                settings.relay_api_key.get_secret_value(),
            )
            log.info(
                "relay_mode", mode="live", base=settings.relay_base_url, llm_enabled=llm is not None
            )
            await _run(conn, live, llm, settings, policy, stop, timeout=0.0)


def main() -> None:
    try:
        asyncio.run(amain())
    except SystemExit:
        log.info("stopped")


if __name__ == "__main__":
    main()
