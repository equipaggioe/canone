"""What the row of every file keeps of it (fastapi.md, «Archivos»)."""

from sqlalchemy.orm import Mapped

from app.models.base import UuidPk


class Stored:
    """A file on disk, named by the id of its row.

    The sweep deletes from disk the one left without a row.
    """

    id: Mapped[UuidPk]
    media_type: Mapped[str]
    size_b: Mapped[int]
    # As the client sent it; it never makes a path.
    name: Mapped[str]
