"""The first view, at /."""

import flet as ft


@ft.component
def home() -> ft.View:
    """Show the app's first view, still empty."""
    return ft.View(route="/", appbar=ft.AppBar(title=ft.Text("PRODUCTO", key="title")))
