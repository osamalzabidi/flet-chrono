from __future__ import annotations

import asyncio
import time
from datetime import timedelta
from typing import (
    Any,
    Optional,
)

import flet as ft

from flet_chrono._common import (
    Callback,
    DurationLike,
    _AsyncLoopMixin,
    _call,
    format_duration,
)
from flet_chrono.types.countdown import CountdownState


class ProgressTimer(ft.Stack, _AsyncLoopMixin):
    """A CountdownState with a circular progress ring behind the digits."""

    def __init__(
        self,
        duration: DurationLike,
        fmt: str = "%M:%S",
        interval: float = 0.1,
        on_complete: Callback = None,
        auto_start: bool = True,
        size: int = 120,
        stroke_width: int = 6,
        color: Optional[str] = None,
        bgcolor: Optional[str] = None,
        text_color: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        if isinstance(duration, timedelta):
            self._total = duration.total_seconds()
        else:
            self._total = float(duration)

        self._fmt = fmt
        self._interval = max(0.02, float(interval))
        self._on_complete = on_complete
        self._auto_start = auto_start
        self._state = CountdownState.IDLE
        self._remaining = self._total
        self._deadline = 0.0
        self._size = size

        self._ring = ft.ProgressRing(
            value=1.0,
            width=size,
            height=size,
            stroke_width=stroke_width,
            color=color,
            bgcolor=bgcolor,
        )
        self._label = ft.Text(
            format_duration(self._total, self._fmt),
            size=max(14, size // 4),
            color=text_color,
        )
        super().__init__(
            controls=[
                self._ring,
                ft.Container(
                    width=size,
                    height=size,
                    alignment=ft.Alignment(0, 0),
                    content=self._label,
                ),
            ],
            width=size,
            height=size,
            **kwargs,
        )

    def start(self) -> "ProgressTimer":
        self._remaining = (
            self._total
            if self._state in (CountdownState.IDLE, CountdownState.DONE)
            else self._remaining
        )
        self._deadline = time.monotonic() + self._remaining
        self._state = CountdownState.RUNNING
        return self

    def pause(self) -> "ProgressTimer":
        if self._state == CountdownState.RUNNING:
            self._remaining = max(0.0, self._deadline - time.monotonic())
            self._state = CountdownState.PAUSED
        return self

    def resume(self) -> "ProgressTimer":
        if self._state == CountdownState.PAUSED:
            self._deadline = time.monotonic() + self._remaining
            self._state = CountdownState.RUNNING
        return self

    def reset(self) -> "ProgressTimer":
        self._remaining = self._total
        self._state = CountdownState.IDLE
        self._ring.value = 1.0
        self._label.value = format_duration(self._total, self._fmt)
        self._safe_update()
        return self

    def is_running(self) -> bool:
        return self._state == CountdownState.RUNNING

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
                    self._ring.value = 0.0
                    self._label.value = format_duration(0, self._fmt)
                    self._safe_update()
                    await _call(self._on_complete)
                else:
                    self._remaining = remaining
                    self._ring.value = (
                        remaining / self._total if self._total > 0 else 0.0
                    )
                    self._label.value = format_duration(remaining, self._fmt)
                    self._safe_update()
        except asyncio.CancelledError:
            pass
