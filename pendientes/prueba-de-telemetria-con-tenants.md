# La prueba de telemetría falla en un producto con tenants

Tema pendiente: **por decidir**.

## Estado (verificado 2026-12-22)

- [postgres.md](../plataformas/postgres.md), «Aislamiento por tenant»: el servidor no arranca si el rol de la app es dueño, superusuario o tiene `BYPASSRLS`. El `lifespan` de `plantilla/server/src/app/main.py` no lo comprueba, porque la plantilla no tiene tenants.
- `test_otlp_variables_export_nothing`, del `test_conventions.py` canónico, arranca la app en un proceso aparte con `TELEMETRY_PROBE`, y ese proceso usa la conexión de `app_database_url`.
- En el job `server` de `plantilla/.github/workflows/ci.yml`, `app_database_url` entra como `postgres`, que es superusuario. Las demás pruebas toman el rol de la app con `SET ROLE` en `conftest.py`, pero el proceso aparte no pasa por ahí.
- Por eso, en un producto con tenants que comprueba el rol al arrancar, la prueba canónica falla. Se reprodujo en Posta, en la distro `Testing`, con `RuntimeError: The database role bypasses row-level security`.

## Qué hay que decidir

| Opción | Qué cambia |
| :--- | :--- |
| a) `TELEMETRY_PROBE` reemplaza la conexión antes de importar la app, como ya reemplaza `events.record` | Solo la prueba. Tampoco toca la base en un producto sin tenants |
| b) El CI de la plantilla entra con el rol de la app (`LOGIN`) en lugar de `postgres` | `ci.yml` y `conftest.py`. El rol de la app tendría que poder tomar el del dueño para el fixture `owner`, que en producción no puede |
| c) La plantilla suma la comprobación del rol al `lifespan`, detrás de una marca del producto con tenants | `main.py` de la plantilla, más la opción a) o la b) |

Recomendación *(propuesta)*: a). Es la que menos toca y mantiene el CI igual a producción.

## Después de decidir

Posta tiene esta decisión como C5 en `docs/planes/canone.md`. Hasta que se resuelva, Posta no adopta el `test_conventions.py` canónico entero.
