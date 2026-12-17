# ADR-0301 · Las comprobaciones que guardan los ADR se pasan todas a `comprobaciones/`

- **Estado:** Aceptada. El usuario lo pidió (2026-12-16)
- **Fecha:** 2026-12-16
- **Alcance:** [`comprobaciones/`](../comprobaciones/README.md), [`principios.md`](../principios.md#antes-de-comprobar) y el «Contexto» de los ADR de Canone

## Contexto

El punto 7 del [ADR-0299](0299-lo-comprobado-del-software-de-terceros-se-registra-en-comprobaciones-de-canone.md) pasaba al registro una comprobación de un ADR solo cuando se necesitaba. Mientras tanto, antes de probar algo hay que buscar en dos lugares: el registro y los ADR.

## Decisión

Reemplaza el punto 7 del ADR-0299.

1. **Todas las comprobaciones del software de terceros que guarda el «Contexto» de un ADR se pasan a `comprobaciones/`**, como un tema de [pendientes/](../pendientes/comprobaciones-de-los-adr.md).
2. **Al cerrarse ese tema, se busca solo en `comprobaciones/`** y en las pruebas de CI de Canone, y `principios.md` deja de nombrar los ADR.

## Consecuencias

- Hasta que se cierre el tema, se sigue buscando también en los ADR.

## Descartado

- **Pasarlas solo cuando se necesitan** (el punto 7 del ADR-0299): deja dos lugares donde buscar sin fecha de cierre.
