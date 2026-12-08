# La plantilla de Qt con PySide6 6.12.1

Tema pendiente: **sin decidir**. `stack.md` fija PySide6 6.12.0, pero percorso y presenze tienen
6.12.1 en su `uv.lock`, que resolvió `pyside6>=6.12.0` sin que nadie la adoptara, contra «Versiones» de `stack.md`;
consola y posta siguen en 6.12.0. Esto es lo que costaría adoptar la 6.12.1 en la plantilla, si una
revisión de `stack.md` la propone.

## Estado (verificado 2026-12-08)

| Qué | Con 6.12.1 | Cómo lo resuelve percorso |
| :--- | :--- | :--- |
| `deptry` en el job `desktop` | La rueda `pyside6` declara `PySide6/QtCore` como su módulo, y deptry da `PySide6` como dependencia transitiva y `pyside6` como no usada | `[tool.deptry.package_module_name_map]` con `pyside6 = "PySide6"` |
| Los `cast()` de `plantilla/qt/theme.py` sobre `option.state`, `option.rect` y `option.palette` | Pyrefly los marca `redundant-cast` | Los quita |
| `QApplication.setFont(font, "QMenu")` | Los stubs piden `bytes`; con `bytes` falla al correr, y con `str` corre | Pasa `str` con `# pyrefly: ignore[bad-argument-type]` |

## Qué hay que decidir

- Si percorso y presenze vuelven a 6.12.0, o si se propone la 6.12.1 para todos.

- Si `plantilla/qt/pyproject.toml` lleva el `package_module_name_map`.
- Cómo queda `plantilla/qt/theme.py` sin los `cast()`.
- Si `qt.md` dice algo de `setFont` con nombre de clase, o basta con la supresión en cada repositorio.
