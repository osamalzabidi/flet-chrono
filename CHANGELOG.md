# Changelog

All notable changes to **flet-3d** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com),
and this project adheres to [Semantic Versioning](https://semver.org).

## - v2.0.0

### Added
* **UI Widget Layout (`flet_chrono.widgets`):**
  * `Clock` — live wall clock that refreshes every N seconds.
  * `Countdown` — countdown with `start`/`pause`/`resume`/`reset` and `on_complete`.
  * `Stopwatch` — count-up timer with `lap()` and `on_lap` callback.
  * `ProgressTimer` — countdown wrapped in a circular progress ring.
  * `Pomodoro` — work / short-break / long-break cycle with automatic round tracking and `on_phase_change`.
  * `format_duration(seconds, fmt)` — public helper, shared by all widgets.

* **Core tools:**
  * `Timer` is now interruptible: `stop()` and `pause()` take effect immediately, even mid-sleep.
  * `Timer.pause()` excludes paused time from `elapsed()`.
  * Lifecycle hooks: `on_start`, `on_stop`, `on_pause`, `on_resume`.
  * Drift compensation — slow callbacks don't cause catch-up bursts.
  * One-shot helpers: `Timer.after(delay, fn)`, `Timer.delay(seconds)`.
  * Context manager: `with Timer(1.0, fn) as t: ...`.
  * Introspection: `elapsed()`, `tick_count`, `last_error`, `is_running()`, `is_paused()`, `is_active()`.
  * `debounce` / `throttle` now support `async def` and expose `.cancel()`, `.flush()`, `.pending`.
  * `debounce(max_wait=...)` caps total delay under a flood of calls.
  * New `throttle` decorator (sync + async, `leading` / `trailing`).

### Changed

* `Timer` default `wait_on_start` is now `False` (first tick fires immediately). Pass `wait_on_start=True` to restore the old behaviour.
* `on_error` now receives the exception (`BaseException`), not a string.
* `debounce` no longer shares one timer across every decorated function — each function gets its own state.
* Flet is now an **optional** dependency. `from flet_chrono import Timer, debounce, throttle` works without Flet installed; widgets are exported only when Flet is available.

### Migration from v1.1.0

* `Timer(callback=..., interval=...)` — works unchanged.
* If you relied on the old default `wait_on_start=True`, pass `wait_on_start=True` explicitly.
* `debounce(0.3)` — works unchanged for sync functions.

## v1.1.0

- Added: wait time before calling callback method
- Added: `on_error` method, when callback throw an exception

## v1.0.2

- Added: `debounce` class.