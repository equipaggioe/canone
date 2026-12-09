"""The rows a holder writes by the ID its client made."""

from typing import cast

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from app.models.base import Base


def of_another(error: IntegrityError, model: type[Base]) -> bool:
    """Tell whether an insert took the ID of a row of another holder.

    The query of the holder found no row with that ID, so a clash on the
    primary key is a row of somebody else, and it answers 404.
    """
    cause = error.orig.__cause__ if error.orig is not None else None
    key = cast("sa.Table", model.__table__).primary_key.name
    return getattr(cause, "constraint_name", None) == key
