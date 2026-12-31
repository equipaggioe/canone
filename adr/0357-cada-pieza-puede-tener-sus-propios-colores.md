# ADR-0357 · Cada pieza puede tener sus propios colores

- **Estado:** Aceptada el 2026-12-31 por el desarrollador
- **Fecha:** 2026-12-31
- **Alcance:** «Tema» de [`transversal.md`](../plataformas/transversal.md)

## Contexto

`brand/tokens/` era la única fuente de los colores de todos los clientes de un producto. Al aplicarlo a la app de
vettore, que tenía su propio diseño, la app lo perdió.

## Decisión

1. Cada pieza de un repositorio es un producto y puede tener sus propios colores, en su tema.
2. `brand/tokens/` es la fuente de los colores de las piezas que no eligen los suyos.

## Consecuencias

- `scripts/tokens.py` sigue generando los colores de `brand/tokens/` en cada cliente, y no comprueba el contraste
  de los que una pieza elige.
