# Comprobaciones de FastAPI

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Un `Enum` con `native_enum=False` lleva su `CHECK` | Solo con `create_constraint=True`. Sin él, la columna es `VARCHAR` sin `CHECK` y no hay aviso | SQLAlchemy 2.1.9; Python 3.13 | Linux y Windows | 2026-12-16 | [test_enum.py](fastapi/test_enum.py) |
