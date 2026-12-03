from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Optional

import flet as ft

from flet_chrono._common import _AsyncLoopMixin


class Clock(ft.Column, _AsyncLoopMixin):
    """A live clock that refreshes every ``interval`` seconds."""

    def __init__(
        self,
        fmt: str = "%H:%M:%S",
        interval: float = 1.0,
        size: int = 24,
        color: Optional[str] = None,
        prefix: str = "",
        suffix: str = "",
        **kwargs: Any,
    ) -> None:
        self._fmt = fmt
        self._interval = max(0.05, float(interval))
        self._prefix = prefix
        self._suffix = suffix
        self._label = ft.Text(self._text_now(), size=size, color=color)
        super().__init__(controls=[self._label], **kwargs)

    def _text_now(self) -> str:
        return f"{self._prefix}{datetime.now().strftime(self._fmt)}{self._suffix}"

    def did_mount(self) -> None:
        self._start_loop(self._loop())

    def will_unmount(self) -> None:
        self._stop_loop()

    async def _loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(self._interval)
                try:
                    self._label.value = self._text_now()
                    self._safe_update()
                except Exception:
                    pass
        except asyncio.CancelledError:
            pass
