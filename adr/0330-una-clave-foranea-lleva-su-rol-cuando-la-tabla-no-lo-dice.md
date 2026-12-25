# ADR-0330 · Una clave foránea lleva su rol cuando el nombre de la tabla no lo dice

- **Estado:** Aceptada el 2026-12-24 por el desarrollador
- **Fecha:** 2026-12-24
- **Alcance:** «Nombres» de [`plataformas/postgres.md`](../plataformas/postgres.md)

## Contexto

La página admitía el rol en el nombre de una clave foránea solo con más de una hacia la misma tabla, o
hacia la propia. En vettore, `payment` guarda qué operador registró un pago, y es su única clave hacia
`account`: tenía que llamarse `account_id`, que se lee como la cuenta que pagó. Otros repositorios ya
nombran así sus columnas, como `trip.driver_user_id` en navetta, y no cumplían.

## Decisión

1. Una clave foránea que es la única hacia su tabla lleva también su rol si el nombre de la tabla no dice
   qué hace ahí esa fila.
2. En ese caso el nombre dice el rol y la tabla: `<rol>_<tabla>_id`.

## Consecuencias

- Una segunda clave hacia la misma tabla no obliga a renombrar la primera.
- Lo que ya cumplía sigue cumpliendo.
- Si el nombre de la tabla alcanza lo decide quien escribe el modelo: ninguna herramienta lo comprueba.
- `session_id` y `request_id`, en `push_fid`, `push_subscription` y `contact_message` de la plantilla,
  acortan el nombre de su tabla y siguen sin cumplir.

## Descartado

- **`<rol>_id` también en ese caso:** `owner_id` no dice si apunta a un usuario, a una cuenta o a una
  organización.
- **Pedir la tabla en todo nombre con rol:** nombres que hoy cumplen, como `blocker_id`, dejarían de
  hacerlo en cuatro repositorios.
- **Dejar la regla:** obliga a nombres que se leen mal.
