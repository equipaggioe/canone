"""comprobaciones/fastapi.md: un Enum con native_enum=False lleva CHECK solo con create_constraint=True."""

import enum

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable


class Kind(enum.StrEnum):
    A = "a"
    B = "b"


def ddl(**opciones: bool) -> str:
    tabla = sa.Table("t", sa.MetaData(), sa.Column("kind", sa.Enum(Kind, native_enum=False, **opciones)))
    return str(CreateTable(tabla).compile(dialect=postgresql.dialect()))


def test_sin_create_constraint_no_hay_check() -> None:
    assert "CHECK" not in ddl()


def test_con_create_constraint_hay_check() -> None:
    assert "CHECK (kind IN ('A', 'B'))" in ddl(create_constraint=True)
