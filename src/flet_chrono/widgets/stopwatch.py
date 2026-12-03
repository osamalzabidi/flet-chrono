from __future__ import annotations

import asyncio
import time
from typing import Any, Optional

import flet as ft

from flet_chrono._common import Callback, _AsyncLoopMixin, format_duration
from flet_chrono.types.stopwatch import StopwatchState


class Stopwatch(ft.Column, _AsyncLoopMixin):
    """A stopwatch display that counts up from zero."""

    def __init__(
        self,
        fmt: str = "%H:%M:%S",
        interval: float = 0.03,
        auto_start: bool = False,
        on_lap: Callback = None,
        size: int = 32,
        color: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        self._fmt = fmt
        self._interval = max(0.01, float(interval))
        self._auto_start = auto_start
        self._on_lap = on_lap
        self._state = StopwatchState.IDLE
        self._started_at = 0.0
        self._accumulated = 0.0
        self._laps: list[float] = []
        self._label = ft.Text(format_duration(0, self._fmt), size=size, color=color)
        super().__init__(controls=[self._label], **kwargs)

    # public API
    def start(self) -> "Stopwatch":
        if self._state != StopwatchState.RUNNING:
            self._started_at = time.monotonic()
            self._state = StopwatchState.RUNNING
        return self

    def pause(self) -> "Stopwatch":
        if self._state == StopwatchState.RUNNING:
            self._accumulated += time.monotonic() - self._started_at
            self._state = StopwatchState.PAUSED
        return self

    def resume(self) -> "Stopwatch":
        if self._state == StopwatchState.PAUSED:
            self._started_at = time.monotonic()
            self._state = StopwatchState.RUNNING
        return self

    def reset(self) -> "Stopwatch":
        self._state = StopwatchState.IDLE
        self._accumulated = 0.0
        self._laps.clear()
        self._label.value = format_duration(0, self._fmt)
        self._safe_update()
        return self

    def stop(self) -> "Stopwatch":
        self.pause()
        return self

    def elapsed(self) -> float:
        if self._state == StopwatchState.RUNNING:
            return self._accumulated + (time.monotonic() - self._started_at)
        return self._accumulated

    def lap(self) -> float:
        current = self.elapsed()
        last = self._laps[-1] if self._laps else 0.0
        split = current - last
        self._laps.append(current)
        try:
            if self._on_lap is not None:
                self._on_lap(split)
        except Exception:
            pass
        return split

    def laps(self) -> tuple[float, ...]:
        return tuple(self._laps)

    def is_running(self) -> bool:
        return self._state == StopwatchState.RUNNING

    # internals
    def did_mount(self) -> None:
        if self._auto_start:
            self.start()
        self._start_loop(self._loop())

    def will_unmount(self) -> None:
        self._stop_loop()

    async def _loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(self._interval)
                if self._state != StopwatchState.RUNNING:
                    continue
                try:
                    self._label.value = format_duration(self.elapsed(), self._fmt)
                    self._safe_update()
                except Exception:
                    pass
        except asyncio.CancelledError:
            pass
