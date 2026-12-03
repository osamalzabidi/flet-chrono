#!/usr/bin/python3
# -*- coding: utf-8 -*-

import flet as ft

from flet_chrono.widgets import Clock, Countdown, ProgressTimer, Stopwatch


def main(page: ft.Page):
    page.title = "flet-chrono demo"
    page.add(
        Clock(size=28),
        Countdown(60, on_complete=lambda: print("done")),
        Stopwatch(fmt="%M:%S.%c", auto_start=True),
        ProgressTimer(120),
    )


ft.run(main)
