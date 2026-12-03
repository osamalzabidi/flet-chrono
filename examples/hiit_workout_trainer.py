import asyncio

import flet as ft

from flet_chrono.widgets import Countdown


def main(page: ft.Page):
    page.title = "HIIT Trainer"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.width = 400
    page.window.height = 560

    plan = [
        ("Warm up", 30),
        ("Sprint", 20),
        ("Rest", 10),
        ("Sprint", 20),
        ("Rest", 10),
        ("Sprint", 20),
        ("Rest", 10),
        ("Cool down", 30),
    ]

    title = ft.Text(plan[0][0], size=28, weight=ft.FontWeight.BOLD)
    progress = ft.Text(f"Step 1 / {len(plan)}", size=14, color=ft.Colors.GREY_500)
    countdown = Countdown(plan[0][1], size=72, auto_start=False)

    async def run_plan():
        for i, (label, secs) in enumerate(plan, start=1):
            title.value = label
            progress.value = f"Step {i} / {len(plan)}"
            countdown.set_duration(secs).start()
            page.update()
            while not countdown.is_done():
                await asyncio.sleep(0.1)
            await asyncio.sleep(0.4)  # small breathing gap between steps
        title.value = "Done!"
        progress.value = ""
        page.update()

    page.add(
        title,
        countdown,
        progress,
        ft.Button(
            "Start workout",
            on_click=lambda e: page.run_task(run_plan),
        ),
    )


if __name__ == "__main__":
    ft.run(main)
