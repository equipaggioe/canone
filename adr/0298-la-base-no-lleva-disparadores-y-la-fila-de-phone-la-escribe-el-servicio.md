# ADR-0298 · La base no lleva disparadores, y la fila de `phone` la escribe el servicio

- **Estado:** Aceptada el 2026-12-12 por el desarrollador
- **Fecha:** 2026-12-12
- **Alcance:** «Restricciones» y «Cumplimiento» de `postgres.md`, «Código por SMS» y
  «Cumplimiento» de `autenticacion.md`, la plantilla de `server/` y `tests/test_conventions.py`

## Contexto

El [ADR-0232](0232-el-codigo-por-sms-se-pide-aparte-vuelve-a-autenticar-y-cuenta-sus-fallos-en-phone.md)
dejó el número en `account` y sus fallos en `phone`, y puso `phone_bound`, un `CONSTRAINT TRIGGER`
diferido al commit, para exigir la fila de cada cuenta con número. El
[ADR-0297](0297-el-producto-completa-lo-que-pasa-al-cerrarse-una-sesion.md) sacó de la base lo que
el producto hace al escribir, pero dejó a `phone_bound` como excepción. El desarrollador no quiere
disparadores en la base.

- Cuatro caminos ponen un número: el registro y el alta del administrador llaman a `sms.bind`, y el
  cambio de teléfono propio y el del administrador, a `sms.rebind`. Los cuatro escriben la fila en
  la transacción del número.
- La fila de `phone` solo se borra en cascada con la cuenta.
- Las pruebas corren en una transacción que se deshace: el disparador diferido nunca corría en
  ellas sin `SET CONSTRAINTS ALL IMMEDIATE`.
- `sms.find` unía `account` con `phone`: una cuenta sin su fila salía como teléfono desconocido, con
  un 404 sin error. Es la razón por la que el ADR-0232 descartó dejar la fila solo al código.

## Decisión

1. **La base no lleva disparadores**, tampoco de restricción. Una regla entre filas que un `CHECK`,
   una clave foránea o un `UNIQUE` no expresan la cumple el servicio que escribe esas filas, en su
   transacción. Reemplaza el punto 4 del ADR-0297 en lo que toca al disparador.
2. La migración de las cuentas de la plantilla deja de crear `phone_bound`: Canone no tiene base
   que migrar, y la plantilla dice cómo queda el esquema. Cada repositorio con cuentas, que sí la
   tiene, borra el disparador con una migración nueva.
3. `sms.find` busca la cuenta por su número y lee su fila con `get_one`: una cuenta con número sin
   su fila es un error del servidor, no un teléfono desconocido. Reemplaza el punto 8 del ADR-0232.
4. `test_database_has_no_triggers` mira la base migrada, en `pg_trigger` y `pg_event_trigger`, en vez
   del texto de las migraciones: comprueba el resultado, y ve también un disparador que arma un SQL
   construido en código o que crea una extensión, que una búsqueda en el texto no encuentra.

## Consecuencias

- Nada en la base impide que un SQL a mano o un camino nuevo ponga un número sin su fila. Lo
  defienden `sms.bind` y `sms.rebind` y las pruebas de cada camino.
- Si pasa, pedir o presentar el código de ese número responde 500 y queda en el registro, en vez de
  un 404 que nadie ve.

## Descartado

- **Conservar `phone_bound` como excepción**: el desarrollador no quiere disparadores, y los
  caminos que ponen un número ya escriben la fila.
- **Mover el número a `phone`**: el ADR-0232 ya lo descartó; se pierde el `CHECK` de que la cuenta
  tiene correo o teléfono, y cada búsqueda por teléfono necesita un join.
- **Llevar los fallos a `account`**: no reusan `Throttled`, y rompe la forma de los demás
  autenticadores, cada uno en su tabla.
- **Crear la fila al primer fallo**: una cuenta sin fila tendría que leerse como cero fallos, y
  `changed_at` no tendría de dónde salir.
- **Una migración nueva en la plantilla**: Canone no tiene base, y sería un parche que cada producto
  nuevo copiaría para crear y borrar el mismo disparador.
- **Editar la migración de las cuentas en un repositorio**: su base ya la aplicó; ahí se usa una
  migración nueva.
