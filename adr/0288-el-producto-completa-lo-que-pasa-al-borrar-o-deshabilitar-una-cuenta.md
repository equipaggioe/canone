# ADR-0288 · El producto completa lo que pasa al borrar o deshabilitar una cuenta, en la misma transacción

- **Estado:** Aceptada el 2026-12-09 por el desarrollador. Lo que responde `erasing` lo cambia el
  [ADR-0326](0326-la-direccion-de-una-cuenta-borrada-queda-retenida-hasta-que-la-liberan.md)
- **Fecha:** 2026-12-09
- **Alcance:** «Cuentas» de `autenticacion.md`, «Proyecto» de `fastapi.md`, la plantilla de `server/` y
  `scripts/verificar.py`

## Contexto

Borrar o deshabilitar una cuenta lo hace el código canónico de las cuentas, que cada repositorio copia
sin editar. La base borra en cascada lo que tiene clave foránea a la cuenta, pero no lo demás: percorso
conserva sus búsquedas sin la cuenta y tiene que pasarlas a canceladas, y otro producto tendrá archivos
en disco, un recurso en otro servicio o un pago que se anonimiza en vez de borrarse. Sin un punto donde
engancharlo, cada repositorio lo resolvería con un trigger, con una tarea periódica que deja una ventana
con el borrado a medias, o editando código canónico.

`services/transport.py` ya es un módulo que cada repositorio completa y que el código canónico llama
(`fastapi.md`, «Correo y SMS»).

## Decisión

1. `services/cleanup.py` es un módulo que cada repositorio completa, como `services/transport.py`:
   declara `erasing(session, account)`, que corre antes de borrar la fila de la cuenta, y
   `disabling(session, account)`, que corre antes de deshabilitarla. La plantilla los trae vacíos.
2. Los dos corren en la transacción de la petición, antes del aviso al titular: si fallan, la cuenta
   queda como estaba y nadie recibe el aviso
   ([Session Basics, *Framing out a begin / commit / rollback block*](../fuentes/sqlalchemy/session_basics.rst)).
3. `account.erase`, el único camino de los dos borrados, llama a `erasing`, y `accounts.disable` llama
   a `disabling`. Deshabilitar de nuevo una cuenta deshabilitada no lo llama.
4. Las pruebas canónicas reemplazan las dos funciones y comprueban que se llaman una vez, con la
   cuenta, y que su fallo deja la cuenta y no avisa. Lo que hace cada producto lo prueba su repositorio.

## Consecuencias

- Lo que el producto tiene que hacer al cerrarse una cuenta ocurre en el mismo paso, o no ocurre nada.
- Una cuenta que se vuelve a habilitar no recupera lo que `disabling` detuvo, igual que no recupera sus
  autenticadores.
- Una llamada a otro servicio dentro de `erasing` alarga la petición y, si falla, la deshace: el
  producto decide si la hace ahí o la deja a una tarea.

## Descartado

- **Un trigger en la base por cada producto.** Pone la regla del producto donde no se lee con el resto
  del código, y no alcanza un archivo en disco ni otro servicio.
- **Una tarea periódica que lo complete después.** Deja una ventana en la que el borrado está a medias.
- **Los eventos del mapper de SQLAlchemy (`before_delete`).** Solo corren en el flush y solo admiten
  operaciones muy limitadas sobre la fila o SQL en la conexión dada; deshabilitar no borra ninguna fila.
  [SQLAlchemy 2.1.9](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_1_9/lib/sqlalchemy/orm/events.py)
- **Editar en cada repositorio el código canónico de las cuentas.** Deja de coincidir con la plantilla.
