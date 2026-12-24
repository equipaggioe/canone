# ADR-0326 · La dirección de una cuenta borrada queda retenida hasta que la liberan

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, en sus puntos 1 a 5. Se eligió al
  construirlo *(propuesta)*: el punto 6, que rechazar una cuenta no retenga su dirección y que retener
  valga también para el borrado que hace un administrador
- **Fecha:** 2026-12-24
- **Alcance:** «Cuentas» y «Tenants» de
  [`plataformas/autenticacion.md`](../plataformas/autenticacion.md), `plantilla/server/` y
  `scripts/verificar.py`

## Contexto

Borrar una cuenta dejaba libres su correo y su teléfono. Donde el alta es abierta
([ADR-0325](0325-un-tenant-tiene-roles-abiertos-que-entran-sin-aprobacion.md)), quien abusa del
servicio borra su cuenta y abre otra con el mismo número, y el producto no lo nota.

La fila de la cuenta se borraba siempre, y un producto cuya historia la nombra no podía: posta conserva
los envíos de un cliente, y tenía su propia ruta para vaciar la cuenta en lugar de borrarla.

## Decisión

1. Es opcional: el repositorio declara `HOLD_ADDRESSES` en `methods.py`, y la plantilla lo trae en
   `False`.
2. Al borrarse una cuenta, el correo y el teléfono quedan retenidos en su tenant. `held_address` guarda
   solo su SHA-256: alcanza para reconocer la dirección cuando alguien la escribe.
3. Con la dirección retenida, nadie se registra ni cambia su cuenta a ella: el servidor responde 409 de
   tipo `address-held`, y el cliente manda a escribir al administrador.
4. La libera quien tiene `approve`, o un superadministrador. Escribe la dirección, ve cuándo se borró
   la cuenta y la libera. Se registra en una cuenta nueva: los datos de la anterior no vuelven, porque
   la app advirtió al borrarla que se perdían.
5. Una dirección liberada que se vuelve a borrar queda retenida otra vez.
6. `erasing` de `services/cleanup.py` responde si la fila de la cuenta queda. Si queda, pierde su
   correo, su teléfono, sus autenticadores y sus sesiones, y lleva `erased_at`: borrar es siempre
   `DELETE /api/account`, también donde la historia nombra la cuenta.

## Consecuencias

- El administrador no ve una lista de direcciones retenidas: con el hash solo se puede comprobar la que
  escribe.
- Un teléfono que la compañía da a otra persona sigue retenido hasta que lo liberan.
- Un repositorio con cuentas suma la tabla `held_address` y la columna `account.erased_at` con su
  migración, `HOLD_ADDRESSES` en `methods.py` y en la llamada de `api_router`, y un `erasing` que
  responde un booleano.

## Descartado

- **HMAC con una clave propia en lugar de SHA-256.** Protege los números si alguien roba la base, y
  agrega una clave que no se puede perder ni cambiar. El desarrollador no lo juzgó necesario para un
  teléfono.
- **Argon2.** Su sal cambia en cada fila: habría que comparar la dirección con todas.
- **Reabrir la cuenta anterior con sus datos.** Contradice la advertencia de que se pierden.
- **Dejar que se registre y solo avisar al administrador.** El abuso ya habría pasado.
- **Una lista de permitidos además de la de retenidos.** Borrar la fila al liberar dice lo mismo, y
  quién la liberó queda en `event_log`.
