# La plantilla de Qt con PySide6 6.12.1

Tema pendiente: **sin decidir**. Lo encontró percorso, que ya usa PySide6 6.12.1; consola sigue en
6.12.0 y no lo ve. Se retoma cuando consola suba de versión.

## Estado (verificado 2026-12-08)

| Qué | Con 6.12.1 | Cómo lo resuelve percorso |
| :--- | :--- | :--- |
| `deptry` en el job `desktop` | La rueda `pyside6` declara `PySide6/QtCore` como su módulo, y deptry da `PySide6` como dependencia transitiva y `pyside6` como no usada | `[tool.deptry.package_module_name_map]` con `pyside6 = "PySide6"` |
| Los `cast()` de `plantilla/qt/theme.py` sobre `option.state`, `option.rect` y `option.palette` | Pyrefly los marca `redundant-cast` | Los quita |
| `QApplication.setFont(font, "QMenu")` | Los stubs piden `bytes`; con `bytes` falla al correr, y con `str` corre | Pasa `str` con `# pyrefly: ignore[bad-argument-type]` |
| El `polish` de un `QProxyStyle` | Las sobrecargas de los stubs son `QApplication`, `QWidget` y `QPalette \| Qt.GlobalColor \| QColor`, las tres con `-> None` | Declara las tres con `@overload` y la implementación con `@override` |

## Qué hay que decidir

- Si `plantilla/qt/pyproject.toml` lleva el `package_module_name_map`.
- Cómo queda `plantilla/qt/theme.py` sin los `cast()`, y si declara el `polish` con sus sobrecargas.
- Si `qt.md` dice algo de `setFont` con nombre de clase, o basta con la supresión en cada repositorio.
