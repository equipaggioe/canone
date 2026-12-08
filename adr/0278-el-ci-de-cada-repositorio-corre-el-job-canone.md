# ADR-0278 · El CI de cada repositorio corre el job `canone`

- **Estado:** Aceptada el 2026-12-08 por el desarrollador.
- **Fecha:** 2026-12-08
- **Alcance:** `repositorio.md` y `scripts/verificar.py`

## Contexto

La plantilla de `ci.yml` trae el job `canone`, que corre `verificar.py` con las variables del
repositorio, y [Distribución](../plataformas/transversal.md#distribución) pide que el CI falle si
falta una variable `RELEASE_`. Ninguna regla exigía el job: percorso no lo tenía y `verificar.py
--repo` daba 0, así que una variable faltante no la veía nadie.

## Decisión

1. `ci.yml` lleva el job `canone`, que corre `verificar.py --repo . --variables` con las variables
   del repositorio.
2. `verificar.py` falla si `ci.yml` no lo tiene.

## Consecuencias

- Las convenciones verificables y las variables de cada repositorio se comprueban en cada push.
- Cada repositorio sin el job, o que lo corre sin `--variables`, lo agrega.
