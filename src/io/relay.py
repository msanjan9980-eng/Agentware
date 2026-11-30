from __future__ import annotations

import asyncio
import random
from typing import Any, Protocol, cast

import httpx


class RelayError(Exception):
    pass


class CircuitOpen(RelayError):
    pass


class RelayLike(Protocol):
    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]: ...

    async def post(
        self,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str,
        retries: int = 4,
    ) -> dict[str, Any]: ...


class RelayClient:
    def __init__(self, http: httpx.AsyncClient, base: str, key: str) -> None:
        self._http = http
        self._base = base.rstrip("/")
        self._key = key
        self._failures = 0
        self._open_until = 0.0

    async def _maybe_circuit(self) -> None:
        if asyncio.get_running_loop().time() < self._open_until:
            raise CircuitOpen("circuit open")

    def _trip(self) -> None:
        self._failures += 1
        if self._failures >= 5:
            self._open_until = asyncio.get_running_loop().time() + 60.0

    async def post(
        self,
        path: str,
        payload: dict[str, Any],
        idempotency_key: str,
        retries: int = 4,
    ) -> dict[str, Any]:
        await self._maybe_circuit()
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Idempotency-Key": idempotency_key,
        }
        for attempt in range(retries):
            try:
                r = await self._http.post(
                    f"{self._base}{path}",
                    json=payload,
                    headers=headers,
                    timeout=15.0,
                )
                r.raise_for_status()
                self._failures = 0
                return cast(dict[str, Any], r.json())
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                retryable = isinstance(e, httpx.TransportError) or (
                    isinstance(e, httpx.HTTPStatusError)
                    and (e.response.status_code == 429 or e.response.status_code >= 500)
                )
                if not retryable or attempt == retries - 1:
                    self._trip()
                    raise RelayError(str(e)) from e
                delay = min(30.0, 0.5 * (2**attempt)) * (0.5 + random.random())
                await asyncio.sleep(delay)
        raise RelayError("unreachable")

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        await self._maybe_circuit()
        r = await self._http.get(
            f"{self._base}{path}",
            params=params,
            headers={"Authorization": f"Bearer {self._key}"},
            timeout=15.0,
        )
        r.raise_for_status()
        return cast(dict[str, Any], r.json())
