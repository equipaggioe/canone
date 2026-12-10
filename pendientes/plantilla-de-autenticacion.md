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
[autenticacion-sin-probar.md](autenticacion-sin-probar.md).

## Qué falta

Revisar esos archivos contra `autenticacion.md` y sus filas de «Cumplimiento»: que cumplan cada
regla y que el documento no tenga reglas que la plantilla no refleje.
