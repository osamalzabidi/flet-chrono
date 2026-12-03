from __future__ import annotations

import asyncio
import time
from datetime import timedelta
from typing import Any, Optional

import flet as ft

from flet_chrono._common import (
    Callback,
    DurationLike,
    _as_seconds,
    _AsyncLoopMixin,
    _call,
    format_duration,
)
from flet_chrono.types.countdown import CountdownState


class Countdown(ft.Column, _AsyncLoopMixin):
    """A countdown display. Call ``start`` / ``pause`` / ``resume`` / ``reset``
    or set ``auto_start=True`` to count immediately."""

    def __init__(
        self,
        duration: DurationLike,
        fmt: str = "%M:%S",
        interval: float = 0.1,
        on_complete: Callback = None,
        auto_start: bool = True,
        size: int = 32,
        color: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        if isinstance(duration, timedelta):
            self._total = duration.total_seconds()
        else:
            self._total = float(duration)
        if self._total < 0:
            raise ValueError("duration must be >= 0")

        self._fmt = fmt
        self._interval = max(0.02, float(interval))
        self._on_complete = on_complete
        self._auto_start = auto_start
        self._state = CountdownState.IDLE
        self._remaining = self._total
        self._deadline = 0.0
        self._label = ft.Text(
            format_duration(self._total, self._fmt), size=size, color=color
        )
        super().__init__(controls=[self._label], **kwargs)

    # public API
    def start(self) -> "Countdown":
        self._remaining = (
            self._total
            if self._state in (CountdownState.IDLE, CountdownState.DONE)
            else self._remaining
        )
        self._deadline = time.monotonic() + self._remaining
        self._state = CountdownState.RUNNING
        self._render()
        return self

    def pause(self) -> "Countdown":
        if self._state == CountdownState.RUNNING:
            self._remaining = max(0.0, self._deadline - time.monotonic())
            self._state = CountdownState.PAUSED
        return self

    def resume(self) -> "Countdown":
        if self._state == CountdownState.PAUSED:
            self._deadline = time.monotonic() + self._remaining
            self._state = CountdownState.RUNNING
        return self

    def reset(self) -> "Countdown":
        self._remaining = self._total
        self._state = CountdownState.IDLE
        self._render()
        return self

    def stop(self) -> "Countdown":
        return self.reset()

    def remaining(self) -> float:
        if self._state == CountdownState.RUNNING:
            return max(0.0, self._deadline - time.monotonic())
        return self._remaining

    def is_running(self) -> bool:
        return self._state == CountdownState.RUNNING

    def is_done(self) -> bool:
        return self._state == CountdownState.DONE

    def set_duration(self, duration: DurationLike) -> "Countdown":
        self._total = _as_seconds(duration)
        self.reset()
        return self

    # internals
    def _render(self) -> None:
        self._label.value = format_duration(self.remaining(), self._fmt)
        self._safe_update()

    def did_mount(self) -> None:
        if self._auto_start and self._state == CountdownState.IDLE:
            self.start()
        self._start_loop(self._loop())

    def will_unmount(self) -> None:
        self._stop_loop()

    async def _loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(self._interval)
                if self._state != CountdownState.RUNNING:
                    continue
                remaining = self._deadline - time.monotonic()
                if remaining <= 0:
                    self._remaining = 0.0
                    self._state = CountdownState.DONE
                    self._label.value = format_duration(0, self._fmt)
                    self._safe_update()
                    await _call(self._on_complete)
                else:
                    self._remaining = remaining
                    self._label.value = format_duration(remaining, self._fmt)
                    self._safe_update()
        except asyncio.CancelledError:
            pass
