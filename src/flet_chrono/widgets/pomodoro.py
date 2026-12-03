from __future__ import annotations

import asyncio
import inspect
import time
from typing import Any, Callable, Optional

import flet as ft

from flet_chrono._common import (
    DurationLike,
    _as_seconds,
    _AsyncLoopMixin,
    format_duration,
)
from flet_chrono.types.countdown import CountdownState
from flet_chrono.types.pomodoro import PomodoroDurationType


class Pomodoro(ft.Column, _AsyncLoopMixin):
    """A Pomodoro cycle: work → short break … → long break, repeat."""

    def __init__(
        self,
        work: DurationLike = 25 * 60,
        short_break: DurationLike = 5 * 60,
        long_break: DurationLike = 15 * 60,
        rounds: int = 4,
        on_phase_change: Optional[Callable[[str, int], Any]] = None,
        auto_start: bool = False,
        show_controls: bool = True,
        fmt: str = "%M:%S",
        interval: float = 0.1,
        **kwargs: Any,
    ) -> None:
        if rounds < 1:
            raise ValueError("rounds must be >= 1")
        self._durations = {
            PomodoroDurationType.WORK: _as_seconds(work),
            PomodoroDurationType.SHORT_BREAK: _as_seconds(short_break),
            PomodoroDurationType.LONG_BREAK: _as_seconds(long_break),
        }
        self._rounds = rounds
        self._on_phase_change = on_phase_change
        self._auto_start = auto_start
        self._fmt = fmt
        self._interval = max(0.02, float(interval))

        self._phase = PomodoroDurationType.WORK
        self._round = 1
        self._state = CountdownState.IDLE
        self._remaining = self._durations[self._phase]
        self._deadline = 0.0

        self._phase_label = ft.Text("Work", size=14, weight=ft.FontWeight.BOLD)
        self._time_label = ft.Text(format_duration(self._remaining, self._fmt), size=48)
        self._round_label = ft.Text(f"Round 1 / {rounds}", size=12)
        self._progress = ft.ProgressBar(value=0.0, width=280)

        controls: list[ft.Control] = [self._progress]
        if show_controls:
            controls.append(
                ft.Row(
                    [
                        ft.Button("Start", on_click=lambda e: self._ui(self.start)),
                        ft.Button("Pause", on_click=lambda e: self._ui(self.pause)),
                        ft.Button("Reset", on_click=lambda e: self._ui(self.reset)),
                        ft.Button("Skip", on_click=lambda e: self._ui(self.skip)),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                )
            )

        super().__init__(
            controls=[
                self._phase_label,
                self._time_label,
                self._round_label,
                *controls,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            **kwargs,
        )

    # public API
    @property
    def phase(self) -> str:
        return self._phase

    @property
    def round(self) -> int:
        return self._round

    def start(self) -> "Pomodoro":
        self._deadline = time.monotonic() + self._remaining
        self._state = CountdownState.RUNNING
        return self

    def pause(self) -> "Pomodoro":
        if self._state == CountdownState.RUNNING:
            self._remaining = max(0.0, self._deadline - time.monotonic())
            self._state = CountdownState.PAUSED
        return self

    def resume(self) -> "Pomodoro":
        if self._state == CountdownState.PAUSED:
            self._deadline = time.monotonic() + self._remaining
            self._state = CountdownState.RUNNING
        return self

    def reset(self) -> "Pomodoro":
        self._state = CountdownState.IDLE
        self._phase = PomodoroDurationType.WORK
        self._round = 1
        self._remaining = self._durations[self._phase]
        self._render()
        return self

    def skip(self) -> "Pomodoro":
        self._advance_phase()
        return self

    def is_running(self) -> bool:
        return self._state == CountdownState.RUNNING

    # internals
    def _ui(self, method: Callable[[], Any]) -> None:
        method()
        self._render()

    def _render(self) -> None:
        names = {
            PomodoroDurationType.WORK: "Work",
            PomodoroDurationType.SHORT_BREAK: "Short break",
            PomodoroDurationType.LONG_BREAK: "Long break",
        }
        self._phase_label.value = names[self._phase]
        self._round_label.value = f"Round {self._round} / {self._rounds}"
        self._time_label.value = format_duration(
            self._state == CountdownState.RUNNING
            and self._deadline - time.monotonic()
            or self._remaining,
            self._fmt,
        )
        total = self._durations[self._phase]
        done = 1.0 - (self._remaining / total if total > 0 else 0.0)
        self._progress.value = min(1.0, max(0.0, done))
        self._safe_update()

    def _advance_phase(self) -> None:
        if self._phase == PomodoroDurationType.WORK:
            if self._round % self._rounds == 0:
                self._phase = PomodoroDurationType.LONG_BREAK
            else:
                self._phase = PomodoroDurationType.SHORT_BREAK
        else:
            if self._phase == PomodoroDurationType.LONG_BREAK:
                self._round = 1
            else:
                self._round += 1
            self._phase = PomodoroDurationType.WORK
        self._remaining = self._durations[self._phase]
        self._deadline = (
            time.monotonic() + self._remaining
            if self._state == CountdownState.RUNNING
            else 0.0
        )
        self._render()
        try:
            if self._on_phase_change is not None:
                result = self._on_phase_change(self._phase, self._round)
                if inspect.isawaitable(result):
                    asyncio.create_task(result)
        except Exception:
            pass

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
                if self._state != CountdownState.RUNNING:
                    continue
                remaining = self._deadline - time.monotonic()
                if remaining <= 0:
                    self._remaining = 0.0
                    self._advance_phase()
                    if self._state == CountdownState.RUNNING:
                        self._deadline = time.monotonic() + self._remaining
                else:
                    self._remaining = remaining
                    total = self._durations[self._phase]
                    done = 1.0 - (remaining / total if total > 0 else 0.0)
                    self._progress.value = min(1.0, max(0.0, done))
                    self._time_label.value = format_duration(remaining, self._fmt)
                    self._safe_update()
        except asyncio.CancelledError:
            pass
