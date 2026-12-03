from __future__ import annotations

import threading
import time
import typing

Callback = typing.Callable[[], typing.Any]
ErrorHandler = typing.Callable[[BaseException], None]
LifecycleHook = typing.Callable[[], None]
AsyncOrSync = typing.Union[Callback, typing.Callable[[], typing.Awaitable[typing.Any]]]


class Timer:
    """A thread-based, interruptible repeating timer.

    Parameters
    ----------
    interval:
        Seconds between ticks. Must be > 0.
    callback:
        Zero-argument callable fired on each tick. May be ``None`` (useful with
        :meth:`delay`).
    on_error:
        Called with the exception if ``callback`` (or a lifecycle hook) raises.
        If ``None``, exceptions are stored in :attr:`last_error` and swallowed.
    on_start, on_stop, on_pause, on_resume:
        Optional zero-arg lifecycle hooks. ``on_start`` runs in the timer thread
        just before the first tick; ``on_stop`` runs in the timer thread as it
        exits (even for ``repeat=False``).
    repeat:
        If ``True`` (default), keep ticking until stopped. If ``False``, fire
        once and stop.
    wait_on_start:
        If ``True``, wait one ``interval`` before the first tick. If ``False``
        (default), fire the first tick immediately.
    daemon:
        Whether the worker thread is a daemon thread.
    """

    _STOPPED = "stopped"
    _RUNNING = "running"
    _PAUSED = "paused"

    def __init__(
        self,
        interval: float = 1.0,
        callback: typing.Optional[Callback] = None,
        *,
        on_error: typing.Optional[ErrorHandler] = None,
        on_start: typing.Optional[LifecycleHook] = None,
        on_stop: typing.Optional[LifecycleHook] = None,
        on_pause: typing.Optional[LifecycleHook] = None,
        on_resume: typing.Optional[LifecycleHook] = None,
        repeat: bool = True,
        wait_on_start: bool = False,
        daemon: bool = True,
    ) -> None:
        if interval <= 0:
            raise ValueError("interval must be > 0")

        self.interval = float(interval)
        self.callback = callback
        self.on_error = on_error
        self.on_start = on_start
        self.on_stop = on_stop
        self.on_pause = on_pause
        self.on_resume = on_resume
        self.repeat = repeat
        self.wait_on_start = wait_on_start
        self.daemon = daemon

        self._cv = threading.Condition(threading.RLock())
        self._state = self._STOPPED
        self._thread: typing.Optional[threading.Thread] = None

        self._tick_count = 0
        self._next_tick = 0.0
        self._started_at: typing.Optional[float] = None
        self._stopped_at: typing.Optional[float] = None
        self._paused_at = 0.0
        self._paused_total = 0.0
        self._last_error: typing.Optional[BaseException] = None

    # State queries
    @property
    def tick_count(self) -> int:
        return self._tick_count

    @property
    def last_error(self) -> typing.Optional[BaseException]:
        return self._last_error

    def is_running(self) -> bool:
        with self._cv:
            return self._state == self._RUNNING

    def is_paused(self) -> bool:
        with self._cv:
            return self._state == self._PAUSED

    def is_active(self) -> bool:
        with self._cv:
            return self._state != self._STOPPED

    def elapsed(self) -> float:
        """Wall-clock seconds the timer has been active, excluding paused time."""
        with self._cv:
            if self._started_at is None:
                return 0.0
            if self._state == self._PAUSED:
                return self._paused_at - self._started_at - self._paused_total
            if self._state == self._STOPPED and self._stopped_at is not None:
                return self._stopped_at - self._started_at - self._paused_total
            return time.monotonic() - self._started_at - self._paused_total

    # Control
    def start(self) -> "Timer":
        with self._cv:
            if self._state != self._STOPPED:
                return self
            now = time.monotonic()
            self._state = self._RUNNING
            self._started_at = now
            self._stopped_at = None
            self._paused_total = 0.0
            self._tick_count = 0
            self._last_error = None
            self._next_tick = now + self.interval if self.wait_on_start else now
            self._thread = threading.Thread(
                target=self._run, name="flet-timer", daemon=self.daemon
            )
            self._thread.start()
            self._cv.notify_all()
        return self

    def stop(
        self, *, wait: bool = True, timeout: typing.Optional[float] = None
    ) -> "Timer":
        with self._cv:
            if self._state != self._STOPPED:
                self._stopped_at = time.monotonic()
            self._state = self._STOPPED
            self._cv.notify_all()
            thread = self._thread
        if wait and thread is not None and thread is not threading.current_thread():
            thread.join(timeout)
        return self

    def pause(self) -> "Timer":
        with self._cv:
            if self._state != self._RUNNING:
                return self
            self._state = self._PAUSED
            self._paused_at = time.monotonic()
            self._cv.notify_all()
        self._fire_hook(self.on_pause)
        return self

    def resume(self) -> "Timer":
        with self._cv:
            if self._state != self._PAUSED:
                return self
            now = time.monotonic()
            pause_duration = now - self._paused_at
            self._paused_total += pause_duration
            self._next_tick += pause_duration
            self._state = self._RUNNING
            self._cv.notify_all()
        self._fire_hook(self.on_resume)
        return self

    def restart(self, *, wait: bool = True) -> "Timer":
        return self.stop(wait=wait).start()

    def wait(self, timeout: typing.Optional[float] = None) -> bool:
        """Block until the timer thread exits. Returns ``True`` if joined."""
        thread = self._thread
        if thread is None:
            return True
        if thread is threading.current_thread():
            return False
        thread.join(timeout)
        return not thread.is_alive()

    def set_interval(self, interval: float) -> "Timer":
        if interval <= 0:
            raise ValueError("interval must be > 0")
        with self._cv:
            self.interval = float(interval)
            self._cv.notify_all()
        return self

    def set_callback(self, callback: typing.Optional[Callback]) -> "Timer":
        with self._cv:
            self.callback = callback
        return self

    # Convenience constructors
    @classmethod
    def every(cls, interval: float, callback: Callback, **kwargs) -> "Timer":
        return cls(interval=interval, callback=callback, **kwargs).start()

    @classmethod
    def after(cls, delay: float, callback: Callback, **kwargs) -> "Timer":
        return cls(
            interval=delay,
            callback=callback,
            repeat=False,
            wait_on_start=True,
            **kwargs,
        ).start()

    @classmethod
    def delay(cls, seconds: float) -> "Timer":
        return cls(
            interval=seconds, callback=None, repeat=False, wait_on_start=True
        ).start()

    # Context manager
    def __enter__(self) -> "Timer":
        return self.start()

    def __exit__(self, *_exc) -> None:
        self.stop()

    def __repr__(self) -> str:
        return (
            f"Timer(interval={self.interval!r}, state={self._state!r}, "
            f"ticks={self._tick_count})"
        )

    # Internals
    def _fire_hook(self, hook: typing.Optional[LifecycleHook]) -> None:
        if hook is None:
            return
        try:
            hook()
        except Exception as exc:
            self._record_error(exc)

    def _record_error(self, exc: BaseException) -> None:
        self._last_error = exc
        if self.on_error is None:
            return
        try:
            self.on_error(exc)
        except Exception:
            pass

    def _run(self) -> None:
        self._fire_hook(self.on_start)
        try:
            while True:
                with self._cv:
                    while self._state != self._STOPPED:
                        if self._state == self._RUNNING:
                            remaining = self._next_tick - time.monotonic()
                            if remaining <= 0:
                                break
                            self._cv.wait(remaining)
                        else:
                            self._cv.wait()
                    if self._state == self._STOPPED:
                        return

                # Fire outside the lock.
                self._tick_count += 1
                cb = self.callback
                if cb is not None:
                    try:
                        cb()
                    except Exception as exc:
                        self._record_error(exc)

                with self._cv:
                    if self._state == self._STOPPED:
                        return
                    if not self.repeat:
                        self._state = self._STOPPED
                        self._stopped_at = time.monotonic()
                        self._cv.notify_all()
                        return
                    self._next_tick += self.interval
                    if self._next_tick <= time.monotonic():
                        self._next_tick = time.monotonic() + self.interval
        finally:
            with self._cv:
                if self._state != self._STOPPED:
                    self._state = self._STOPPED
                    self._stopped_at = time.monotonic()
                self._cv.notify_all()
            self._fire_hook(self.on_stop)
