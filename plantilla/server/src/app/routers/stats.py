"""The door of the statistics of the landing.

Caddy asks it before each request to /stats/.
"""

from http import HTTPStatus

from fastapi import APIRouter

from app.dependencies import SuperadminDep

router = APIRouter(prefix="/stats", tags=["stats"])


# despliegue.md, «Estadísticas»: only a superadmin reaches the panel
# of GoatCounter.
@router.get("/access", status_code=HTTPStatus.NO_CONTENT)
async def check(_: SuperadminDep) -> None:
    """Answer 204 to a superadmin.

    Another account gets 403, and no session, 401.
    """
