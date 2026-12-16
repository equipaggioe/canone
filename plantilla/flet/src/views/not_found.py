"""What a route that does not exist shows."""

from gettext import gettext as _

import flet as ft


@ft.component
def not_found() -> ft.Control:
    """Say that the route does not exist.

    A control and not a View: with manage_views, the Router puts it
    in one.
    """
    return ft.Text(_("No existe la página {0}.").format(ft.use_route_location()))
