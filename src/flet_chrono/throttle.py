from __future__ import annotations

import asyncio
import inspect
import threading
import time
import typing
from functools import update_wrapper

Callback = typing.Callable[[], typing.Any]
AsyncOrSync = typing.Union[Callback, typing.Callable[[], typing.Awaitable[typing.Any]]]


class throttle:
    """Run a sync or async function at most once per ``interval`` seconds.

    ``leading``: fire immediately on the first call in a window.
    ``trailing``: if calls arrive during a cooldown, fire one more at the end
    (with the most recent arguments).
    """

    def __init__(
        self,
        interval: float = 1.0,
        *,
        leading: bool = True,
        trailing: bool = True,
    ) -> None:
        if interval <= 0:
            raise ValueError("interval must be > 0")
        self.interval = float(interval)
        self.leading = leading
        self.trailing = trailing

    def __call__(self, func: AsyncOrSync) -> typing.Any:
        if inspect.iscoroutinefunction(func):
            return _AsyncThrottled(func, self.interval, self.leading, self.trailing)
        return _SyncThrottled(func, self.interval, self.leading, self.trailing)


class _SyncThrottled:
    def __init__(self, func: Callback, interval: float, leading: bool, trailing: bool):
        self._func = func
        self._interval = interval
        self._leading = leading
        self._trailing = trailing
        self._lock = threading.RLock()
        self._next_allowed = 0.0
        self._pending_args: typing.Optional[tuple] = None
        self._pending_kwargs: typing.Optional[dict] = None
        self._timer: typing.Optional[threading.Timer] = None
        update_wrapper(self, func)

    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> typing.Any:
        fire_now = False
        with self._lock:
            now = time.monotonic()
            if now >= self._next_allowed:
                self._next_allowed = now + self._interval
                if self._leading:
                    fire_now = True
                else:
                    self._pending_args = args
                    self._pending_kwargs = kwargs
                    self._schedule()
            elif self._trailing:
                self._pending_args = args
                self._pending_kwargs = kwargs
                self._schedule()
        if fire_now:
            return self._func(*args, **kwargs)
        return None

    def _schedule(self) -> None:
        if self._timer is not None:
            return
        delay = max(0.0, self._next_allowed - time.monotonic())
        self._timer = threading.Timer(delay, self._fire)
        self._timer.daemon = True
        self._timer.start()

    def _fire(self) -> typing.Any:
        with self._lock:
            self._timer = None
            args = self._pending_args
            kwargs = self._pending_kwargs
            self._pending_args = None
            self._pending_kwargs = None
            if args is None:
                return None
            self._next_allowed = time.monotonic() + self._interval
        return self._func(*args, **(kwargs or {}))

    def cancel(self) -> None:
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._pending_args = None
            self._pending_kwargs = None

    def flush(self) -> typing.Any:
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
        return self._fire()

    @property
    def pending(self) -> bool:
        return self._timer is not None


class _AsyncThrottled:
    def __init__(
        self,
        func: typing.Callable[..., typing.Awaitable[typing.Any]],
        interval: float,
        leading: bool,
        trailing: bool,
    ):
        self._func = func
        self._interval = interval
        self._leading = leading
        self._trailing = trailing
        self._next_allowed = 0.0
        self._pending_args: typing.Optional[tuple] = None
        self._pending_kwargs: typing.Optional[dict] = None
        self._handle: typing.Optional[asyncio.Handle] = None
        update_wrapper(self, func)

    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        loop = asyncio.get_running_loop()
        now = time.monotonic()
        if now >= self._next_allowed:
            self._next_allowed = now + self._interval
            if self._leading:
                loop.create_task(self._func(*args, **kwargs))
                return
            self._pending_args = args
            self._pending_kwargs = kwargs
            self._schedule(loop)
        elif self._trailing:
            self._pending_args = args
            self._pending_kwargs = kwargs
            self._schedule(loop)

    def _schedule(self, loop: asyncio.AbstractEventLoop) -> None:
        if self._handle is not None:
            return
        delay = max(0.0, self._next_allowed - time.monotonic())
        self._handle = loop.call_later(delay, self._fire, loop)

    def _fire(self, loop: asyncio.AbstractEventLoop) -> None:
        self._handle = None
        args = self._pending_args
        kwargs = self._pending_kwargs
        self._pending_args = None
        self._pending_kwargs = None
        if args is None:
            return
        self._next_allowed = time.monotonic() + self._interval
        loop.create_task(self._func(*args, **(kwargs or {})))

    def cancel(self) -> None:
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        self._pending_args = None
        self._pending_kwargs = None

    async def flush(self) -> typing.Any:
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        args = self._pending_args
        kwargs = self._pending_kwargs
        self._pending_args = None
        self._pending_kwargs = None
        if args is None:
            return None
        self._next_allowed = time.monotonic() + self._interval
        return await self._func(*args, **(kwargs or {}))

    @property
    def pending(self) -> bool:
        return self._handle is not None
