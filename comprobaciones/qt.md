# Qt

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `pyside6-deploy` pasa a Nuitka el `extra_args` del `.spec` tal como está escrito | No: lo parte como un shell POSIX y pierde las barras invertidas. `--report=C:\ProgramData\runner\...\report.xml` dejó el reporte en `ProgramDatarunner...report.xml`, una ruta relativa. Con `/` llega entero | PySide6 6.12.0; Nuitka 4.3.5 | Windows | 2026-12-17 | A mano |
| El `--report` de Nuitka lista cada módulo compilado como un elemento `<module name="...">`, y no lista los que deja fuera `--nofollow-import-to` | Sí: `<nuitka-compilation-report>` con 611 `<module>`; los seis módulos de `--nofollow-import-to` no aparecen, y solo quedan en los `<option>` de la línea de comandos | Nuitka 4.3.5 | Windows | 2026-12-17 | A mano |
