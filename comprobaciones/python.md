# Comprobaciones de Python

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `uv version <versión> --no-sync` cambia la versión del proyecto sin tocar nada más | Cambia `[project].version` en `pyproject.toml` y la línea `version` del paquete del proyecto en `uv.lock`, y nada más; con `--offline` no necesita red | uv 0.13.10 | Windows | 2026-12-16 | A mano |
