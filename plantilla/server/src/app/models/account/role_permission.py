"""What each role may do, which a superadmin changes."""

from sqlalchemy.orm import Mapped, mapped_column

from app.enums import Permission, Role
from app.models.base import Base


class RolePermission(Base):
    """A permission that a role has, in every tenant.

    It starts with the ones of methods.PERMISSIONS, which a seeder
    writes once. The superadmin has them all, without a row.
    """

    __tablename__ = "role_permission"

    role: Mapped[Role] = mapped_column(primary_key=True)
    permission: Mapped[Permission] = mapped_column(primary_key=True)
