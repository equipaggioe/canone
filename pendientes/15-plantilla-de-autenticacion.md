# Revisar la plantilla de autenticación

Tema pendiente: **por revisar, sin decidir**.

## Estado (verificado 2026-12-10)

La plantilla de autenticación existe y son estos archivos de [plantilla/](../plantilla/README.md):

| Pieza | Dónde | Tipo |
| :--- | :--- | :--- |
| Los archivos del servidor que nombra cada sección de [autenticacion.md](../plataformas/autenticacion.md), salvo `clients.py`, `dependencies.py`, `methods.py`, `push.py`, `services/cleanup.py`, `services/transport.py`, `tests/test_transport.py` y la migración | `plantilla/server/` | Canónico |
| `server/src/app/colors.py` | `plantilla/server/src/app/` | Generado, por `scripts/tokens.py` |
| `packages/passkey/` | `plantilla/packages/passkey/` | Canónico |
| `packages/sms/` | `plantilla/packages/sms/` | Canónico |

Lo que falta probar de ella en dispositivos y servicios está aparte, en
[07-autenticacion-sin-probar.md](07-autenticacion-sin-probar.md).

## Hecho (2026-12-23)

- Cada prueba que nombra «Cumplimiento» de `autenticacion.md` existe en la plantilla (213), y cada
  archivo de sus líneas «Plantilla:» existe (78). Faltaba `test_every_close_runs_the_cleanup_of_the_product`,
  nombrada desde el ADR-0297 y nunca escrita: ya está en `tests/test_sessions.py`.
- «Tenants» se construyó junto con su documento (ADR-0320), con una fila de «Cumplimiento» por regla.

## Qué falta

Revisar regla por regla el resto de `autenticacion.md` contra el código: que cada regla se cumpla
aunque no tenga fila en «Cumplimiento», y que el documento no tenga reglas que la plantilla no
refleje.
