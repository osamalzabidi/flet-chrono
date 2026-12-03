import flet as ft

from flet_chrono import throttle


def main(page: ft.Page):
    page.title = "Throttled handler"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.width = 420
    page.window.height = 480

    received = ft.Text("Clicks received: 0", size=16)
    sent = ft.Text("Sent to analytics: 0", size=16, color=ft.Colors.BLUE)
    state = {"n": 0, "s": 0}

    @throttle(1.0)
    def send_analytics():
        state["s"] += 1
        sent.value = f"Sent to analytics: {state['s']}"
        page.update()

    def on_click(e):
        state["n"] += 1
        received.value = f"Clicks received: {state['n']}"
        page.update()
        send_analytics()

    page.add(
        received,
        sent,
        ft.Button("Click me", on_click=on_click),
        ft.Text(
            "Only one analytics call per second is sent.",
            size=11,
            color=ft.Colors.GREY_500,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
