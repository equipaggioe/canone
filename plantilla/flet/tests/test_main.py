"""The app opens on its first view."""

import flet.testing as ftt


async def test_opens_home(flet_app: ftt.FletTestApp) -> None:
    """The first view shows the product's name."""
    tester = flet_app.tester
    await tester.pump_and_settle()
    assert (await tester.find_by_key("title")).count == 1
