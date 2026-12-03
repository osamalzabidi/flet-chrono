import flet as ft

from flet_chrono.types import PomodoroDurationType
from flet_chrono.widgets import Pomodoro


def main(page: ft.Page):
    page.title = "Pomodoro"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.width = 400
    page.window.height = 560

    completed = ft.Text("Completed pomodoros: 0", size=12)
    state = {"n": 0, "phase": PomodoroDurationType.WORK}

    def on_phase(phase: str, rnd: int):
        # A work block just ended → we entered a break
        if (
            state["phase"] == PomodoroDurationType.WORK
            and phase != PomodoroDurationType.WORK
        ):
            state["n"] += 1
            completed.value = f"Completed pomodoros: {state['n']}"
            page.update()
        state["phase"] = phase

    page.add(
        Pomodoro(
            work=25 * 60,
            short_break=5 * 60,
            long_break=15 * 60,
            rounds=4,
            on_phase_change=on_phase,
        ),
        completed,
    )


if __name__ == "__main__":
    ft.run(main)
