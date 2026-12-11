import flet as ft
import requests

API_URL = "https://6af9c79e6d8b86fb22d73939.mockapi.io/api/bookstore/Books"
TIMEOUT = 10

# Palette: ink-blue text on a paper-grey ground, one deep teal accent.
INK = "#1F2A37"
PAPER = "#F3F4F1"
ACCENT = "#0F766E"
MUTED = "#6B7280"
DANGER = "#B42318"


# Flet version compatibility
def pad(left=0, right=0, top=0, bottom=0):
    return ft.Padding(left=left, right=right, top=top, bottom=bottom)


def pad_sym(horizontal=0, vertical=0):
    return ft.Padding(left=horizontal, right=horizontal, top=vertical, bottom=vertical)


def border_all(width, color):
    if hasattr(ft, "Border") and hasattr(ft.Border, "all"):
        return ft.Border.all(width, color)
    return ft.border.all(width, color)


def option(text):
    if hasattr(ft, "DropdownOption"):
        return ft.DropdownOption(text)
    return ft.dropdown.Option(text)



# API layer
def api_get_books():
    r = requests.get(API_URL, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def api_get_book(book_id):
    r = requests.get(f"{API_URL}/{book_id}", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def api_add_book(book):
    r = requests.post(API_URL, json=book, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def api_update_book(book_id, book):
    r = requests.put(f"{API_URL}/{book_id}", json=book, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def api_delete_book(book_id):
    r = requests.delete(f"{API_URL}/{book_id}", timeout=TIMEOUT)
    r.raise_for_status()


# UI
def main(page: ft.Page):
    page.title = "Bookstore"
    page.bgcolor = PAPER
    page.padding = 0
    page.window.width = 520
    page.window.height = 760
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.theme_mode = ft.ThemeMode.LIGHT

    # helpers that work across Flet versions (0.2x and 1.x)
    def open_dialog(dlg):
        if hasattr(page, "show_dialog"):
            page.show_dialog(dlg)
        else:
            page.open(dlg)

    def close_dialog(dlg):
        if hasattr(page, "pop_dialog"):
            page.pop_dialog()
        else:
            page.close(dlg)

    def notify(message, error=False):
        snack = ft.SnackBar(
            ft.Text(message, color="white"),
            bgcolor=DANGER if error else INK,
        )
        open_dialog(snack)

    # state / widgets
    books_list = ft.ListView(expand=True, spacing=8, padding=pad(left=16, right=16, bottom=24))
    loading = ft.ProgressBar(color=ACCENT, visible=False)
    count_text = ft.Text("", color=MUTED, size=13)

    def set_loading(on):
        loading.visible = on
        page.update()

    def empty_state():
        return ft.Container(
            padding=40,
            alignment=ft.Alignment(0, 0) if hasattr(ft, "Alignment") else ft.alignment.center,
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.MENU_BOOK_OUTLINED, size=48, color=MUTED),
                    ft.Text("No books yet", size=18, weight=ft.FontWeight.W_600, color=INK),
                    ft.Text("Add your first book to get started.", color=MUTED),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
        )

    def book_tile(book):
        title = book.get("title") or "Untitled"
        author = book.get("author") or "Unknown author"
        rating = book.get("rating") or "–"
        return ft.Container(
            bgcolor="white",
            border_radius=12,
            border=border_all(1, "#E5E7EB"),
            padding=pad(left=16, right=8, top=10, bottom=10),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(title, size=16, weight=ft.FontWeight.W_600, color=INK),
                            ft.Text(author, size=13, color=MUTED),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Icon(ft.Icons.STAR_ROUNDED, size=16, color=ACCENT),
                                ft.Text(str(rating), weight=ft.FontWeight.W_600, color=ACCENT),
                            ],
                            spacing=2,
                            tight=True,
                        ),
                        padding=pad_sym(horizontal=8, vertical=4),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.EDIT_OUTLINED,
                        tooltip="Edit book",
                        icon_color=INK,
                        on_click=lambda e, b=book: show_form(b),
                    ),
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE,
                        tooltip="Delete book",
                        icon_color=DANGER,
                        on_click=lambda e, b=book: confirm_delete(b),
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def error_state(title, detail):
        return ft.Container(
            padding=24,
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.CLOUD_OFF_OUTLINED, size=44, color=DANGER),
                    ft.Text(title, size=18, weight=ft.FontWeight.W_600, color=INK),
                    ft.Text(detail, color=MUTED, selectable=True),
                    ft.Text(f"Endpoint: {API_URL}", size=12, color=MUTED, selectable=True),
                    ft.FilledButton("Try again", icon=ft.Icons.REFRESH, on_click=lambda e: load_books()),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
        )

    def load_books(e=None):
        set_loading(True)
        books_list.controls.clear()
        count_text.value = ""
        try:
            books = api_get_books()
            if isinstance(books, list) and books:
                books_list.controls.extend(book_tile(b) for b in books)
                count_text.value = f"{len(books)} book{'s' if len(books) != 1 else ''}"
            else:
                books_list.controls.append(empty_state())
                count_text.value = "0 books"
        except requests.exceptions.HTTPError as err:
            status = err.response.status_code if err.response is not None else "?"
            body = (err.response.text[:200] if err.response is not None else "").strip()
            if status == 404:
                
                books_list.controls.append(empty_state())
                books_list.controls.append(
                    ft.Text(
                        "The API returned 404 for the list. That's normal for an empty "
                        "MockAPI resource, but it also happens when the URL is wrong. "
                        f"URL used: {API_URL}",
                        selectable=True,
                        size=12,
                        color=MUTED,
                        text_align=ft.TextAlign.CENTER,
                    )
                )
                count_text.value = "0 books"
                return
            title = f"The API returned an error ({status})"
            detail = body or str(err)
            books_list.controls.append(error_state(title, detail))
        except requests.exceptions.RequestException as err:
            books_list.controls.append(
                error_state("Couldn't reach the API", f"Check your internet connection. Details: {err}")
            )
        except ValueError as err:
            books_list.controls.append(
                error_state("The API sent back something that isn't JSON", str(err))
            )
        finally:
            set_loading(False)

    # add / edit dialog
    def show_form(book=None):
        editing = book is not None
        title_f = ft.TextField(label="Title", value=(book or {}).get("title", ""), autofocus=True)
        author_f = ft.TextField(label="Author", value=(book or {}).get("author", ""))
        rating_f = ft.Dropdown(
            label="Rating",
            value=str((book or {}).get("rating") or "") or None,
            options=[option(str(i)) for i in range(1, 11)],
        )

        def save(e):
            if not title_f.value.strip() or not author_f.value.strip():
                title_f.error_text = "Enter a title" if not title_f.value.strip() else None
                author_f.error_text = "Enter an author" if not author_f.value.strip() else None
                page.update()
                return
            payload = {
                "title": title_f.value.strip(),
                "author": author_f.value.strip(),
                "rating": rating_f.value or "",
            }
            close_dialog(dlg)
            set_loading(True)
            try:
                if editing:
                    api_update_book(book["id"], payload)
                    notify("Book updated")
                else:
                    api_add_book(payload)
                    notify("Book added")
            except requests.exceptions.RequestException as err:
                notify(f"Couldn't save book: {err}", error=True)
            load_books()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Edit book" if editing else "Add book"),
            content=ft.Container(
                width=360,
                content=ft.Column([title_f, author_f, rating_f], tight=True, spacing=14),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: close_dialog(dlg)),
                ft.FilledButton("Save changes" if editing else "Add book", on_click=save),
            ],
        )
        open_dialog(dlg)

    # delete confirmation (also re-fetches the book to verify it is gone)
    def confirm_delete(book):
        def do_delete(e):
            close_dialog(dlg)
            set_loading(True)
            try:
                api_delete_book(book["id"])
                try:
                    api_get_book(book["id"])
                    notify("Book deleted, but the API still returns it", error=True)
                except requests.exceptions.HTTPError:
                    notify("Book deleted")  # 404 after delete = confirmed gone
            except requests.exceptions.RequestException as err:
                notify(f"Couldn't delete book: {err}", error=True)
            load_books()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Delete this book?"),
            content=ft.Text(f"“{book.get('title', 'Untitled')}” will be removed from the store."),
            actions=[
                ft.TextButton("Keep book", on_click=lambda e: close_dialog(dlg)),
                ft.FilledButton(
                    "Delete book",
                    on_click=do_delete,
                    style=ft.ButtonStyle(bgcolor=DANGER, color="white"),
                ),
            ],
        )
        open_dialog(dlg)

    # layout
    header = ft.Container(
        padding=pad(left=20, right=8, top=24, bottom=12),
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Text("Bookstore", size=30, weight=ft.FontWeight.W_800, color=INK),
                        count_text,
                    ],
                    spacing=0,
                    expand=True,
                ),
                ft.FilledButton(
                    "Add book",
                    icon=ft.Icons.ADD,
                    on_click=lambda e: show_form(),
                    style=ft.ButtonStyle(bgcolor=ACCENT, color="white"),
                ),
                ft.IconButton(
                    icon=ft.Icons.REFRESH,
                    tooltip="Refresh list",
                    icon_color=INK,
                    on_click=load_books,
                ),
            ],
        ),
    )

    page.add(
        ft.Column([header, loading, books_list], expand=True, spacing=0)
    )
    load_books()


if __name__ == "__main__":
    ft.run(main) if hasattr(ft, "run") else ft.app(target=main)
