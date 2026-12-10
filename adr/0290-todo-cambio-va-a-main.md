# ADR-0290 · Todo cambio va a `main`, sin ramas para los cambios grandes

- **Estado:** Aceptada el 2026-12-10 por el desarrollador
- **Fecha:** 2026-12-10
- **Alcance:** «Git» de `repositorio.md`

## Contexto

`repositorio.md` pedía que los cambios grandes fueran en una rama y se integraran cuando pasara
CI. Cada repositorio lo trabaja una sola persona, que hace sus commits en `main`, y la regla no
se seguía. El CI corre con cada push a `main` y una versión sale solo de un tag, que se crea
después de ver el CI en verde.

## Decisión

1. Todo cambio va a `main`, también uno grande.

## Consecuencias

- Un commit que rompe el CI queda en `main` hasta el siguiente, que lo arregla. No llega a un
  servidor: `release.yml` corre con un tag.

## Descartado

- Una rama por cambio grande: con una sola persona por repositorio no evita nada que no evite ya
  crear el tag después del CI, y deja ramas que integrar.
