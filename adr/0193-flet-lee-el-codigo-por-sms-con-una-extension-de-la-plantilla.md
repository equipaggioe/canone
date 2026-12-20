# ADR-0193 · Flet lee el código por SMS con una extensión que copia la plantilla

- **Estado:** Aceptada. El usuario eligió leer el código del SMS con una extensión, por la experiencia
  del usuario, y copiarla desde la plantilla en vez de darle un repositorio propio (2026-11-18)
- **Fecha:** 2026-11-19
- **Alcance:** [`plataformas/flet.md`](../plataformas/flet.md), «Código por SMS»;
  [`stack.md`](../stack.md), «Flet»; `plantilla/packages/sms/`, `plantilla/README.md` y
  `scripts/verificar.py`

## Contexto

- Con el teclado de Samsung, un `TextField` de Flet con `AutofillHint.ONE_TIME_CODE` no ofrece el
  código del SMS ([comprobaciones/flet.md](../comprobaciones/flet.md)).
- Ningún paquete de PyPI da a Flet el SMS Retriever.
- Una extensión sobre sms_autofill no construye con el AGP de Flet, y una sobre smart_auth construye
  y recibe el código sin que el usuario toque nada ([comprobaciones/flet.md](../comprobaciones/flet.md)).

## Decisión

1. **La extensión `flet_sms` vive en `plantilla/packages/sms/` y se copia sin editar** al
   `packages/sms/` del repositorio cuya app de Flet lee el código por SMS. `verificar.py` compara la
   copia.
2. **`flet_sms` usa smart_auth 4.0.0** y lee los 6 dígitos que siguen al `#` de la última línea.

## Consecuencias

- Una corrección de la extensión se hace en la plantilla y se propaga a cada repositorio.
- Flutter sigue con sms_autofill: su versión de AGP la elige el proyecto.

## Descartado

- **Un repositorio propio para la extensión:** un repositorio entero para una sola función.
- **Que el usuario escriba el código:** peor experiencia en cada registro y cada recuperación.
- **sms_autofill:** no construye con Flet 1.1.2.
