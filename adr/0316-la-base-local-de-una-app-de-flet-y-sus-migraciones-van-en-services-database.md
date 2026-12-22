# ADR-0316 · La base local de una app de Flet y sus migraciones van en `services/database/`

- **Estado:** Aceptada. El usuario pidió el 2026-12-22 que el árbol de `flet.md` admita las migraciones de una base local, y eligió `services/database/alembic/`
- **Fecha:** 2026-12-22
- **Alcance:** [`flet.md`](../plataformas/flet.md), «Proyecto» y «Almacenamiento», y `scripts/verificar.py`

## Contexto

La caja de servizio, en Flet, guarda una copia de su restaurante en una base local, con migraciones de Alembic: `env.py`, `script.py.mako` y `versions/`, en una carpeta `migrations/`. `flet build` empaqueta solo `src/`, así que las migraciones viajan dentro. El árbol de «Proyecto» admite en `services/` un módulo o una carpeta de dominio con módulos, a dos niveles, y `verificar.py` reportaba cada archivo de `migrations/` como fuera del árbol. El servidor de canone ya guarda las suyas en `alembic/`, con `env.py`, `README`, `script.py.mako` y `versions/`, lo que crea `alembic init` ([tutorial de Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html)), que dice que la carpeta puede llamarse como sea y vive en el código de la app.

## Decisión

1. Una base local de una app de Flet va en `services/database/`, con sus módulos.
2. Sus migraciones de Alembic van en `services/database/alembic/`: `env.py`, `README`, `script.py.mako` y `versions/<revisión>_<cambio>.py`, el mismo nombre y los mismos archivos que el `alembic/` del servidor.
3. `verificar.py` admite esos archivos en el árbol de `flet.md`, y ningún otro bajo `services/database/alembic/`.

## Consecuencias

- Una app con base local cumple el árbol sin un ADR propio que nombre cada migración.
- Una migración nueva no cambia lo que comprueba `verificar.py`.

## Descartado

- **Un ADR en el repositorio que se aparte del árbol:** «Se aparta de» nombra cada incumplimiento, y cada migración nueva sería uno más.
- **Las migraciones fuera de `src/`:** `flet build` no las empaquetaría, y la app no podría aplicarlas en el dispositivo.
- **`services/database/migrations/`, como la tenía servizio:** otro nombre que el del servidor, y sin el `README` que crea `alembic init`.
