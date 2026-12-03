import flet as ft

from flet_chrono import debounce

FRUITS = [
    "apple",
    "apricot",
    "avocado",
    "banana",
    "blueberry",
    "cherry",
    "date",
    "dragon fruit",
    "elderberry",
    "fig",
    "grape",
    "kiwi",
    "lemon",
    "lime",
    "mango",
    "melon",
    "orange",
    "papaya",
    "peach",
    "pear",
    "pineapple",
    "plum",
    "raspberry",
    "strawberry",
    "watermelon",
]


def main(page: ft.Page):
    page.title = "Debounced search"
    page.window.width = 420
    page.window.height = 560
    page.padding = 16

    results = ft.ListView(expand=True, spacing=2)
    status = ft.Text("Type to search", size=11, color=ft.Colors.GREY_500)

    def do_search(e):
        query = (search_field.value or "").strip().lower()
        results.controls.clear()
        if not query:
            status.value = "Type to search"
        else:
            matched = [x for x in FRUITS if query in x]
            for item in matched:
                results.controls.append(ft.ListTile(title=ft.Text(item), dense=True))
            status.value = f"{len(matched)} result(s) for “{query}”"
        page.update()

    search_field = ft.TextField(
        hint_text="Search fruit…",
        autofocus=True,
        on_change=debounce(0.3, max_wait=1.0)(do_search),
    )

    page.add(search_field, status, results)


if __name__ == "__main__":
    ft.run(main)
