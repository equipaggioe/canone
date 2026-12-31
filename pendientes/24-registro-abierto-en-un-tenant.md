# Dar de alta a otra persona en un tenant

Tema pendiente: **sin decidir**. Propuesta de posta del 2026-12-23. Su otra parte, los clientes que se
registran solos, la cerró el
[ADR-0325](../adr/0325-un-tenant-tiene-roles-abiertos-que-entran-sin-aprobacion.md).

## Estado (verificado 2026-12-30)

Una cuenta de un tenant se da de alta con el enlace de su tenant o con una invitación
([autenticacion.md](../plataformas/autenticacion.md#invitaciones)), que no crea la cuenta hasta que la
persona acepta: no sirve a quien la necesita en el momento. En posta, la sucursal registra con
nombre y teléfono a quien llega sin cuenta, y si el teléfono ya existe en ese tenant, da esa cuenta
(EM-04). Lo hace con una ruta propia, y se aparta con su ADR-0004.

## Qué se propone

Un permiso nuevo, como `register`, deja a una cuenta del tenant crear la de otra persona con un rol
abierto, por su dirección: si la dirección ya tiene cuenta en ese tenant, responde esa cuenta, sin
crear otra. La cuenta creada así no tiene autenticador hasta que su titular entra con el código.

## Qué hay que decidir

- Si se acepta, y con qué nombre.
- Si la cuenta que crea la sucursal avisa a su titular, y si el alta por otra persona deja rastro en
  `event_log`.
