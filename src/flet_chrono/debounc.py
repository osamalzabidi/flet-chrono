from __future__ import annotations

import asyncio
import inspect
import threading
import time
import typing
from functools import update_wrapper

Callback = typing.Callable[[], typing.Any]
AsyncOrSync = typing.Union[Callback, typing.Callable[[], typing.Awaitable[typing.Any]]]


class debounce:
    """Debounce a sync or async function.

    The wrapped callable exposes ``cancel()``, ``flush()`` and ``pending``.
    """

    def __init__(
        self,
        timeout: float = 1.0,
        *,
        max_wait: typing.Optional[float] = None,
    ) -> None:
        if timeout < 0:
            raise ValueError("timeout must be >= 0")
        if max_wait is not None and max_wait < timeout:
            raise ValueError("max_wait must be >= timeout")
        self.timeout = float(timeout)
        self.max_wait = None if max_wait is None else float(max_wait)

    def __call__(self, func: AsyncOrSync) -> typing.Any:
        if inspect.iscoroutinefunction(func):
            return _AsyncDebounced(func, self.timeout, self.max_wait)
        return _SyncDebounced(func, self.timeout, self.max_wait)


class _SyncDebounced:
    def __init__(
        self, func: Callback, timeout: float, max_wait: typing.Optional[float]
    ):
        self._func = func
        self._timeout = timeout
        self._max_wait = max_wait
        self._lock = threading.RLock()
        self._timer: typing.Optional[threading.Timer] = None
        self._pending_args: typing.Optional[tuple] = None
        self._pending_kwargs: typing.Optional[dict] = None
        self._first_call_at: typing.Optional[float] = None
        update_wrapper(self, func)

    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        with self._lock:
            now = time.monotonic()
            if self._first_call_at is None:
                self._first_call_at = now
            self._pending_args = args
            self._pending_kwargs = kwargs
            if self._timer is not None:
                self._timer.cancel()
            delay = self._timeout
            if self._max_wait is not None:
                elapsed = now - self._first_call_at
                remaining = self._max_wait - elapsed
                if remaining < delay:
                    delay = max(0.0, remaining)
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
            self._first_call_at = None
        if args is None:
            return None
        return self._func(*args, **(kwargs or {}))

    def cancel(self) -> None:
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._pending_args = None
            self._pending_kwargs = None
            self._first_call_at = None

    def flush(self) -> typing.Any:
        return self._fire()

    @property
    def pending(self) -> bool:
        return self._timer is not None


class _AsyncDebounced:
    def __init__(
        self,
        func: typing.Callable[..., typing.Awaitable[typing.Any]],
        timeout: float,
        max_wait: typing.Optional[float],
    ):
        self._func = func
        self._timeout = timeout
        self._max_wait = max_wait
        self._handle: typing.Optional[asyncio.Handle] = None
        self._pending_args: typing.Optional[tuple] = None
        self._pending_kwargs: typing.Optional[dict] = None
        self._first_call_at: typing.Optional[float] = None
        update_wrapper(self, func)

    def __call__(self, *args: typing.Any, **kwargs: typing.Any) -> None:
        loop = asyncio.get_running_loop()
        now = time.monotonic()
        if self._first_call_at is None:
            self._first_call_at = now
        self._pending_args = args
        self._pending_kwargs = kwargs
        if self._handle is not None:
            self._handle.cancel()
        delay = self._timeout
        if self._max_wait is not None:
            elapsed = now - self._first_call_at
            remaining = self._max_wait - elapsed
            if remaining < delay:
                delay = max(0.0, remaining)
        self._handle = loop.call_later(delay, self._fire, loop)

    def _fire(self, loop: asyncio.AbstractEventLoop) -> None:
        self._handle = None
        args = self._pending_args
        kwargs = self._pending_kwargs
        self._pending_args = None
        self._pending_kwargs = None
        self._first_call_at = None
        if args is None:
            return
        loop.create_task(self._func(*args, **(kwargs or {})))

    def cancel(self) -> None:
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        self._pending_args = None
        self._pending_kwargs = None
        self._first_call_at = None

    async def flush(self) -> typing.Any:
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        args = self._pending_args
        kwargs = self._pending_kwargs
        self._pending_args = None
        self._pending_kwargs = None
        self._first_call_at = None
        if args is None:
            return None
        return await self._func(*args, **(kwargs or {}))

    @property
    def pending(self) -> bool:
        return self._handle is not None
