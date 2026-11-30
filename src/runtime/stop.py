from __future__ import annotations

import asyncio
import contextlib
import pathlib
import signal


class StopToken:
    def __init__(self, flag_file: str = "STOP_AGENT.txt") -> None:
        self._event = asyncio.Event()
        self._flag = pathlib.Path(flag_file)
        for sig in (signal.SIGINT, signal.SIGTERM):
            with contextlib.suppress(ValueError, AttributeError):
                signal.signal(sig, lambda *_: self._event.set())

    def check(self) -> None:
        if self._flag.exists() or self._event.is_set():
            raise SystemExit("stop requested")
