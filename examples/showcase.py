import flet as ft

from flet_chrono import debounce, throttle
from flet_chrono.types import PomodoroDurationType
from flet_chrono.widgets import (
    Clock,
    Countdown,
    Pomodoro,
    ProgressTimer,
    Stopwatch,
)


def card(title: str, subtitle: str, *content: ft.Control) -> ft.Container:
    return ft.Container(
        padding=20,
        border_radius=14,
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.WHITE),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
        content=ft.Column(
            [
                ft.Text(title, size=16, weight=ft.FontWeight.BOLD),
                ft.Text(subtitle, size=11, color=ft.Colors.GREY_500),
                ft.Divider(height=1),
                *content,
            ],
            spacing=10,
        ),
    )


def clock_tab() -> ft.Control:
    return ft.Column(
        [
            card(
                "Clock",
                "Live wall clock — updates every second on the event loop.",
                Clock(fmt="%H:%M:%S", interval=1.0, size=48),
                Clock(fmt="%A, %d %B %Y", interval=1.0, size=16),
            )
        ],
        spacing=16,
    )


def countdown_tab() -> ft.Control:
    cd = Countdown(60, fmt="%M:%S", size=56, auto_start=False)
    status = ft.Text("Idle", size=12, color=ft.Colors.GREY_500)

    def start(e):
        cd.start()
        status.value = "Running"

    def pause(e):
        cd.pause()
        status.value = "Paused"

    def resume(e):
        cd.resume()
        status.value = "Running"

    def reset(e):
        cd.reset()
        status.value = "Idle"

    return ft.Column(
        [
            card(
                "Countdown",
                "Starts at 60s. Pause / resume / reset from the buttons.",
                cd,
                status,
                ft.Row(
                    [
                        ft.Button("Start", on_click=start),
                        ft.Button("Pause", on_click=pause),
                        ft.Button("Resume", on_click=resume),
                        ft.Button("Reset", on_click=reset),
                    ],
                    wrap=True,
                ),
            )
        ],
        spacing=16,
    )


def stopwatch_tab() -> ft.Control:
    sw = Stopwatch(fmt="%M:%S.%c", size=56)
    laps = ft.ListView(height=140, spacing=2)
    state = {"n": 0}

    def start(e):
        sw.start()

    def stop(e):
        sw.pause()

    def reset(e):
        sw.reset()
        laps.controls.clear()
        state["n"] = 0

    def lap(e):
        split = sw.lap()
        state["n"] += 1
        laps.controls.insert(
            0,
            ft.Text(
                f"Lap {state['n']:02d}   +{split:6.2f}s",
                size=12,
                font_family="monospace",
            ),
        )
        laps.update()

    return ft.Column(
        [
            card(
                "Stopwatch",
                "Centisecond precision. Laps stack newest-first.",
                sw,
                ft.Row(
                    [
                        ft.Button("Start", on_click=start),
                        ft.Button("Stop", on_click=stop),
                        ft.Button("Lap", on_click=lap),
                        ft.Button("Reset", on_click=reset),
                    ],
                    wrap=True,
                ),
                laps,
            )
        ],
        spacing=16,
    )


def progress_timer_tab() -> ft.Control:
    pt = ProgressTimer(30, size=160, stroke_width=10, auto_start=False)
    status = ft.Text("Press Start", size=12, color=ft.Colors.GREY_500)

    def start(e):
        pt.start()
        status.value = "Running"

    def reset(e):
        pt.reset()
        status.value = "Press Start"

    return ft.Column(
        [
            card(
                "Progress timer",
                "30s countdown with a circular progress ring.",
                ft.Row([pt], alignment=ft.MainAxisAlignment.CENTER),
                status,
                ft.Row(
                    [
                        ft.Button("Start", on_click=start),
                        ft.Button("Reset", on_click=reset),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            )
        ],
        spacing=16,
    )


def pomodoro_tab() -> ft.Control:
    completed = ft.Text("Completed pomodoros: 0", size=12, color=ft.Colors.GREY_500)
    state = {"n": 0, "phase": PomodoroDurationType.WORK}

    def on_phase(phase: str, rnd: int):
        if (
            state["phase"] == PomodoroDurationType.WORK
            and phase != PomodoroDurationType.WORK
        ):
            state["n"] += 1
            completed.value = f"Completed pomodoros: {state['n']}"
            completed.update()
        state["phase"] = phase

    return ft.Column(
        [
            card(
                "Pomodoro",
                "25 / 5 / 15 minute cycle, 4 rounds then a long break.",
                Pomodoro(
                    work=25 * 60,
                    short_break=5 * 60,
                    long_break=15 * 60,
                    rounds=4,
                    on_phase_change=on_phase,
                ),
                completed,
            )
        ],
        spacing=16,
    )


def decorators_tab() -> ft.Control:
    search_status = ft.Text("Type to search", size=11, color=ft.Colors.GREY_500)
    search_results = ft.ListView(height=140, spacing=2)

    FRUITS = [
        "apple",
        "apricot",
        "avocado",
        "banana",
        "blueberry",
        "cherry",
        "date",
        "fig",
        "grape",
        "kiwi",
        "lemon",
        "mango",
        "orange",
        "papaya",
        "peach",
        "pear",
        "plum",
        "strawberry",
        "watermelon",
    ]

    def do_search(e):
        q = (search_field.value or "").strip().lower()
        search_results.controls.clear()
        if q:
            matched = [x for x in FRUITS if q in x]
            search_results.controls.extend(ft.Text(x, size=12) for x in matched)
            search_status.value = f"{len(matched)} result(s) for “{q}”"
        else:
            search_status.value = "Type to search"
        search_results.update()
        search_status.update()

    search_field = ft.TextField(
        label="Search (debounced 300 ms)",
        on_change=debounce(0.3, max_wait=1.0)(do_search),
    )

    throttle_count = ft.Text("0 analytics calls sent", size=12)

    @throttle(1.0)
    def send_analytics():
        n = int(throttle_count.value.split()[0]) + 1
        throttle_count.value = f"{n} analytics calls sent"
        throttle_count.update()

    click_count = ft.Text("0 clicks", size=12)

    def on_click(e):
        n = int(click_count.value.split()[0]) + 1
        click_count.value = f"{n} clicks"
        click_count.update()
        send_analytics()

    return ft.Column(
        [
            card(
                "debounce",
                "The callback fires 300 ms after typing stops (or every 1 s under constant typing).",
                search_field,
                search_status,
                search_results,
            ),
            card(
                "throttle",
                "Every click is counted, but analytics is sent at most once per second.",
                click_count,
                throttle_count,
                ft.Button("Click me", on_click=on_click),
            ),
        ],
        spacing=16,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )


def main(page: ft.Page):
    page.title = "flet-chrono showcase"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.window.width = 560
    page.window.height = 760

    tabs = ft.Tabs(
        length=6,
        selected_index=0,
        animation_duration=200,
        expand=True,
        content=ft.Column(
            expand=True,
            controls=[
                ft.TabBar(
                    tabs=[
                        ft.Tab(label="Clock", icon=ft.Icons.SCHEDULE),
                        ft.Tab(label="Countdown", icon=ft.Icons.HOURGLASS_BOTTOM),
                        ft.Tab(label="Stopwatch", icon=ft.Icons.TIMER),
                        ft.Tab(label="Ring", icon=ft.Icons.DONUT_LARGE),
                        ft.Tab(label="Pomodoro", icon=ft.Icons.LOCAL_CAFE),
                        ft.Tab(label="Decorators", icon=ft.Icons.AUTO_AWESOME),
                    ]
                ),
                ft.TabBarView(
                    expand=True,
                    controls=[
                        clock_tab(),
                        countdown_tab(),
                        stopwatch_tab(),
                        progress_timer_tab(),
                        pomodoro_tab(),
                        decorators_tab(),
                    ],
                ),
            ],
        ),
    )

    page.add(
        ft.Container(
            padding=ft.Padding.symmetric(horizontal=20, vertical=14),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.TIMER, size=20),
                    ft.Text("flet-chrono", size=16, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True),
                    ft.Text("v2.0.0", size=11, color=ft.Colors.GREY_500),
                ],
            ),
        ),
        ft.Divider(height=1),
        ft.Container(padding=20, expand=True, content=tabs),
    )


if __name__ == "__main__":
    ft.run(main)
