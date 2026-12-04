# Flet Chrono v2.0.0

`flet-chrono` is a small toolkit for anything time-related in Python and Flet:

- **Plain timers** — an interruptible, drift-corrected repeating `Timer`, plus `debounce` and `throttle` decorators. No Flet required.
- **Flet widgets** — drop-in `Clock`, `Countdown`, `Stopwatch`, `ProgressTimer`, and `Pomodoro` controls.

### 🎬 Video Demos

**Flet Chrono Full Demo**
![Demo](media/demo.gif)


## Installation

```bash
pip install flet-chrono
```

## Core — `Timer`, `debounce`, `throttle`

### `Timer`

```python
from flet_chrono import Timer

t = Timer(1.0, lambda: print("tick"))
t.start()
# ...
t.pause()
t.resume()
t.stop()
```

Lifecycle: `on_start`, `on_stop`, `on_pause`, `on_resume`, `on_error`.
One-shots: `Timer.after(2.0, fn)`. Delays: `Timer.delay(5.0)`.
Context manager: `with Timer(0.5, fn) as t: ...`.

### `debounce` / `throttle`

```python
from flet_chrono import debounce, throttle

@debounce(0.3, max_wait=2.0)
def save(query): ...

@throttle(1.0)
def on_scroll(dy): ...
```

Both detect `async def` and dispatch through the running event loop. Both expose `.cancel()`, `.flush()`, `.pending`.

## Widgets

### `Clock` — live wall clock

```python
from flet_chrono.widgets import Clock

Clock(fmt="%H:%M:%S", interval=1.0, size=32)
```

### `Countdown` — countdown with hooks

```python
from flet_chrono.widgets import Countdown

cd = Countdown(
    duration=5 * 60,
    fmt="%M:%S",
    on_complete=lambda: print("done!"),
    auto_start=False,
)
# cd.start() / cd.pause() / cd.resume() / cd.reset()
```

### `Stopwatch` — count up with laps

```python
from flet_chrono.widgets import Stopwatch

sw = Stopwatch(fmt="%M:%S.%c", on_lap=lambda split: print("lap:", split))
sw.start()
sw.lap()
sw.pause()
```

### `ProgressTimer` — countdown in a ring

```python
from flet_chrono.widgets import ProgressTimer

ProgressTimer(duration=60, size=140, stroke_width=8)
```

### `Pomodoro` — work/break cycle

```python
from flet_chrono.widgets import Pomodoro

Pomodoro(
    work=25 * 60,
    short_break=5 * 60,
    long_break=15 * 60,
    rounds=4,
    on_phase_change=lambda phase, rnd: print(phase, rnd),
)
```

## Full example

```python
import flet as ft
from flet_chrono.widgets import Clock, Countdown, Stopwatch, ProgressTimer

def main(page: ft.Page):
    page.title = "flet-chrono demo"
    page.add(
        Clock(size=28),
        Countdown(60, on_complete=lambda: print("done")),
        Stopwatch(fmt="%M:%S.%c"),
        ProgressTimer(120),
    )

ft.run(main)
```

## Formatting durations

The widgets and `format_duration()` share a small DSL:

| Token | Meaning |
|---|---|
| `%D` | days |
| `%H` | hours (days folded in) |
| `%M` | minutes (0–59) |
| `%S` | seconds (0–59) |
| `%L` | milliseconds |
| `%c` | centiseconds |

```python
from flet_chrono import format_duration

format_duration(3725.5, "%H:%M:%S")  # '01:02:05'
format_duration(3725.5, "%M:%S")     # '02:05' (minutes wrap at 60)
```
