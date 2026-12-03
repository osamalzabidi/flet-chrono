import random

import flet as ft

from flet_chrono.widgets import Clock, TimerControl


def main(page: ft.Page):
    page.title = "Live dashboard"
    page.window.width = 640
    page.window.height = 400
    page.padding = 24

    live_time = ft.Text(size=12, color=ft.Colors.GREY_500)
    requests = ft.Text("0", size=24, weight=ft.FontWeight.BOLD)
    last_update = ft.Text("—", size=11, color=ft.Colors.GREY_500)

    state = {"n": 0}

    def simulate_poll():
        state["n"] += random.randint(1, 3)
        requests.value = str(state["n"])
        last_update.value = f"last poll: {ft.datetime if False else ''}"
        # (kept simple: real apps format a timestamp here)
        page.update()

    poller = TimerControl(interval_s=2.0, callback=simulate_poll)

    page.add(
        poller,
        ft.Column(
            [
                ft.Text("Current time", size=12, color=ft.Colors.GREY_500),
                Clock(fmt="%H:%M:%S", size=32, interval=1.0),
                ft.Divider(),
                ft.Text(
                    "Requests received (polls every 2 s)",
                    size=12,
                    color=ft.Colors.GREY_500,
                ),
                requests,
                last_update,
            ],
            spacing=12,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
