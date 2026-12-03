from __future__ import annotations

import asyncio
import inspect
from datetime import timedelta
from typing import Any, Awaitable, Callable, Optional, Union

DurationLike = Union[int, float, timedelta]
Callback = Optional[Callable[[], Union[None, Awaitable[None]]]]


def format_duration(seconds: float, fmt: str = "%M:%S") -> str:
    """Format ``seconds`` using ``fmt``.

    Tokens (all zero-padded):
        %D — days
        %H — hours (days folded in; safe for long durations)
        %M — minutes (0-59)
        %S — seconds (0-59)
        %L — milliseconds (0-999)
        %c — centiseconds (0-99)
    """
    seconds = max(0.0, float(seconds))
    total = seconds
    days = int(total // 86400)
    hours = int((total % 86400) // 3600)
    minutes = int((total % 3600) // 60)
    secs = int(total % 60)
    millis = int((total % 1) * 1000)
    centis = int((total % 1) * 100)
    return (
        fmt.replace("%D", f"{days:02d}")
        .replace("%H", f"{hours + days * 24:02d}")
        .replace("%M", f"{minutes:02d}")
        .replace("%S", f"{secs:02d}")
        .replace("%L", f"{millis:03d}")
        .replace("%c", f"{centis:02d}")
    )


def _as_seconds(d: DurationLike) -> float:
    if isinstance(d, timedelta):
        return d.total_seconds()
    return float(d)


async def _call(cb: Callback, *args: Any) -> None:
    if cb is None:
        return
    try:
        result = cb(*args) if args else cb()
        if inspect.isawaitable(result):
            await result
    except Exception:
        pass


# Common base for the async-driven widgets
class _AsyncLoopMixin:
    _task: Optional[asyncio.Task] = None
    _interval: float = 0.1

    def _safe_update(self) -> None:
        try:
            self.update()  # type: ignore[attr-defined]
        except Exception:
            pass

    def _start_loop(self, coro) -> None:
        if self._task is not None and not self._task.done():
            return
        try:
            self._task = asyncio.create_task(coro)
        except RuntimeError:
            self._task = None

    def _stop_loop(self) -> None:
        if self._task is not None and not self._task.done():
            self._task.cancel()
        self._task = None
