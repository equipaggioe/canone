# Registro abierto en un tenant

Tema pendiente: **sin decidir**. Propuesta de posta, que el desarrollador eligió el 2026-12-23.

## Estado (verificado 2026-12-23)

«Tenants» de [autenticacion.md](../plataformas/autenticacion.md#tenants): una cuenta de un tenant no
se da de alta con el registro abierto ni la crea un superadministrador; se da de alta con el enlace
de su tenant, y la aprueba una cuenta con `approve` ([ADR-0320](../adr/0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md)).
`OPEN_REGISTRATION` de `methods.py` vale solo para las cuentas sin tenant.

En posta, el cliente de una paquetería se registra solo, con su teléfono y un código por SMS, y
entra en el momento (CL-01). La sucursal registra con nombre y teléfono a quien llega sin cuenta, y
si el teléfono ya existe en esa paquetería, da esa cuenta (EM-04). Con la regla de hoy, cada cliente
esperaría a que alguien de la paquetería lo apruebe, y la sucursal no podría registrarlo.

## Qué se propone

- El repositorio declara en `methods.py` los roles con registro abierto en un tenant, como
  `OPEN_ROLES = {Role.CUSTOMER}`. Quien entra por el enlace de su tenant (o con el tenant que ya
  conoce la app) y verifica su dirección con el código nace aprobado con ese rol.
- Un permiso nuevo, como `register`, deja a una cuenta del tenant crear la de otra persona con un rol
  de registro abierto, por su dirección: si la dirección ya tiene cuenta en ese tenant, responde esa
  cuenta, sin crear otra. La cuenta creada así no tiene autenticador hasta que su titular entra con
  el código.
- Los demás roles siguen con el enlace y la aprobación.

## Qué hay que decidir

- Si se acepta, y con qué nombres (`OPEN_ROLES`, `register`).
- Si la cuenta que crea la sucursal avisa a su titular, y si el alta por otra persona deja rastro en
  `event_log`.

## Cuándo se retoma

Antes de que posta adopte las cuentas de canone (C2 de su `docs/planes/canone.md`): los clientes
dependen de esto.
