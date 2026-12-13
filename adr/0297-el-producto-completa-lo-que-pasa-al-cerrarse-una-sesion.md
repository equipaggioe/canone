# ADR-0297 · El producto completa lo que pasa al cerrarse una sesión, y un disparador solo hace cumplir la integridad

- **Estado:** Aceptada el 2026-12-12 por el desarrollador. El punto 4, en lo que toca al disparador, lo reemplaza el [ADR-0298](0298-la-base-no-lleva-disparadores-y-la-fila-de-phone-la-escribe-el-servicio.md)
- **Fecha:** 2026-12-12
- **Alcance:** «Sesión» de `autenticacion.md`, «Restricciones» de `postgres.md`, la plantilla de
  `server/` y `tests/test_conventions.py`

## Contexto

Una sesión se cierra por muchos caminos del código canónico: cerrar sesión, cerrar otra o todas
las demás, el superadministrador, la cuenta deshabilitada, un reúso del token, un login nuevo con
el token viejo y la purga de las vencidas. Cada repositorio los copia sin editar. banditore
termina la jornada de un vendedor con la sesión que la empezó, y con ella vencen sus paradas: la
fila de la jornada se borra en cascada con la sesión, y para vencer las paradas puso un
disparador en la base. Es la salida que el
[ADR-0288](0288-el-producto-completa-lo-que-pasa-al-borrar-o-deshabilitar-una-cuenta.md) ya había
descartado para la cuenta.

## Decisión

1. `services/cleanup.py` declara también `closing(session, closed)`, con el id y la cuenta de cada
   sesión que se cierra. La plantilla lo trae vacío.
2. `sessions.drop`, por donde pasa todo cierre, y `sessions.purge` lo llaman antes de borrar las
   filas, en la transacción del cierre: si falla, ninguna sesión se cierra. Borrar la cuenta no lo
   llama: lo cubre `erasing`.
3. Las pruebas canónicas reemplazan `closing` y comprueban que cada camino lo llama una vez, con
   la sesión todavía en su tabla.
4. **Lo que el producto hace al escribir o borrar una fila va en `services/`, nunca en un
   disparador.** Un disparador solo hace cumplir una regla de integridad entre filas que un
   `CHECK`, una clave foránea o un `UNIQUE` no expresan, como `CONSTRAINT TRIGGER` que rechaza la
   escritura sin cambiar nada: es lo que hace `phone_bound` de la migración de las cuentas. Una
   prueba de `test_conventions.py` falla si una migración crea otro.

## Consecuencias

- La regla del producto se lee en `services/` con las demás, se prueba igual y puede mandar un
  aviso o llamar a otro servicio, que un disparador no puede.
- Un camino nuevo que cierre sesiones en la plantilla pasa por `drop`, o llama a `closing`.
- Un SQL escrito a mano que borra una sesión no corre `closing`: las sesiones se cierran por el
  servidor.
- Un repositorio que de verdad necesite un disparador, para algo que tiene que cumplirse aunque
  escriba algo que no es el servidor, se aparta con un ADR propio.

## Descartado

- **Un disparador en la base**, el de banditore: la regla queda en una migración, donde no se lee
  con el resto del producto, no avisa a nadie y la prueba de convenciones no la ve.
- **Vencer al leer**: cada consulta tendría que asentar antes lo vencido, y la hora del cierre se
  perdería.
- **Los eventos del mapper de SQLAlchemy**: un borrado en cascada de la base no pasa por el ORM.
