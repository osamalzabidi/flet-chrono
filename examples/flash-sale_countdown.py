from datetime import datetime, timedelta

import flet as ft

from flet_chrono.widgets import Countdown


def main(page: ft.Page):
    page.title = "Flash sale"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.width = 420
    page.window.height = 480

    end_at = datetime.now() + timedelta(hours=3, minutes=45)
    remaining = max(0.0, (end_at - datetime.now()).total_seconds())

    header = ft.Text("⚡ Flash sale", size=26, weight=ft.FontWeight.BOLD)
    sub = ft.Text("Ends in", size=12, color=ft.Colors.GREY_500)
    cta = ft.Button(
        "Buy now",
        style=ft.ButtonStyle(bgcolor=ft.Colors.RED_600, color=ft.Colors.WHITE),
    )

    def on_complete():
        cta.disabled = True
        sub.value = "Sale ended"
        header.value = "⌛ Sale ended"
        page.update()

    countdown = Countdown(
        duration=remaining,
        fmt="%H:%M:%S",
        size=48,
        interval=1.0,
        on_complete=on_complete,
    )

    page.add(
        header,
        sub,
        countdown,
        cta,
        ft.Button("Restart", on_click=lambda e: countdown.reset().start()),
    )


if __name__ == "__main__":
    ft.run(main)
