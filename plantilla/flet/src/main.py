"""The app: its theme, its languages and its views."""

import gettext
from pathlib import Path

import flet as ft

import theme
from views.home import home
from views.not_found import not_found

# The catalogs of gettext, one per language:
# locales/<language>/LC_MESSAGES/PIEZA.po.
LOCALES = Path(__file__).parent / "locales"
DOMAIN = "PIEZA"
# The base language goes first: a language not in the list falls on it.
LANGUAGES = [ft.Locale("es")]


@ft.component
def routes() -> ft.Control:
    """Route each path to its view, one view per level of the path."""
    return ft.Router(
        [ft.Route(index=True, component=home)],
        not_found=not_found,
        manage_views=True,
    )


async def main(page: ft.Page) -> None:
    """Paint the theme the user chose and show the view of the route."""
    gettext.bindtextdomain(DOMAIN, LOCALES)
    gettext.textdomain(DOMAIN)
    page.title = "PRODUCTO"
    page.locale_configuration = ft.LocaleConfiguration(
        supported_locales=LANGUAGES, current_locale=LANGUAGES[0]
    )
    await theme.apply(page, ft.SharedPreferences())
    page.render_views(routes)


ft.run(main)
