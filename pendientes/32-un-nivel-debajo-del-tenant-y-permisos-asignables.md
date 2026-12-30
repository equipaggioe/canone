# Un nivel debajo del tenant, y permisos que se asignan

Tema pendiente: **sin decidir**. Lo pidió el desarrollador el 2026-12-29, al responder las preguntas de las
cuentas de navetta, con presenze como modelo.

## Estado (verificado 2026-12-29)

### El nivel debajo del tenant

Tres productos dividen un tenant, y una parte de sus cuentas alcanza solo su división:

| Producto | Tenant | División | Quién queda limitado a ella |
| :--- | :--- | :--- | :--- |
| navetta | El transportista | La empresa cliente | Su administrador y sus pasajeros |
| presenze | El negocio | La empresa | Todos los roles, salvo el administrador del negocio |
| servizio | El negocio | El restaurante | El gerente, el cajero y el mesero |

[autenticacion.md](../plataformas/autenticacion.md#tenants) llega hasta el tenant. Leído en la plantilla:

- El enlace lleva solo el tenant, y `GET /api/auth/join/{tenantId}` responde solo su nombre. `JoinData` podría
  recibir la división, pero nada la limita después.
- `approve` y `recover` valen en todo el tenant: `accounts.listing` filtra por `tenant_id`, y `tenants.reaches`
  compara el tenant y el rol. El administrador de una empresa vería y aprobaría las cuentas de las demás.

### Los permisos de cada rol

Canone los fija en el código, en `PERMISSIONS`, y el
[ADR-0320](../adr/0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md)
descartó las tablas editables. Los cuatro productos con tenants los tienen editables:

| Producto | Quién los cambia | Para quién valen |
| :--- | :--- | :--- |
| posta (ADR-0004) | El superadministrador, en el panel. `approve` y `recover` siguen en el código | Un rol, en todos los tenants |
| presenze (ADR-0013) | El superadministrador, en el desktop | Un rol, en todos los tenants |
| servizio (ADR-0027) | El superadministrador la base, y el administrador la de su tenant | Un rol en un tenant, y una persona |
| navetta | El superadministrador, solo por la API | Un rol, en todos los tenants |

## Cómo lo resuelve presenze

| Qué | Cómo | Dónde |
| :--- | :--- | :--- |
| Alcance de un rol | Cada rol declara el suyo: `system`, `tenant` o `company`. Cada permiso declara en qué alcances vale | `Role` y `Permission`, construido |
| Límite de una petición | Sale de la cuenta, nunca de la petición. Un rol de empresa sin empresa responde 403, y no cae al tenant | `get_current_scope`, construido |
| Lo de otra empresa | 404. Lo que manda el cliente solo reduce el resultado | `TenantScopedService`, construido |
| Lo que vale para todo el tenant | Un rol de empresa lo lee, y no lo escribe | ADR-0020, construido |
| Dar un rol | Solo uno cuyos permisos ya tiene, y de un alcance que no sea más amplio | `rules.grants`, ADR-0071, construido |
| Enlace del alta | Lleva el id de la empresa, sirve para cualquiera y no vence, porque siempre hay aprobación | Q73 y Q76 de su plan, **sin construir** |
| Aprobación | La da quien tiene el permiso y alcanza a esa empresa, y ahí elige el rol | Q74 de su plan, **sin construir** |

navetta agrega un caso que esa regla no cubre: al administrador de una empresa lo aprueba solo quien alcanza todo
el transportista. Con «solo los roles cuyos permisos ya tiene», un administrador de empresa nombraría a otro.

## Qué se propone

1. La cuenta puede llevar una división de su tenant, y nula es «todo el tenant». El producto dice qué tabla es y
   qué roles la piden.
2. El enlace es del tenant o de una de sus divisiones, y la cuenta que nace de él queda en ella. Quien se da de
   alta no la elige.
3. `approve` y `recover` alcanzan lo mismo que la cuenta que los tiene: su división o todo el tenant.
4. Quien está limitado a una división no da ni alcanza un rol que tiene `approve`. Cubre el caso de navetta.
5. `PERMISSIONS` dice con qué empieza cada rol, y el superadministrador lo cambia desde el panel, igual para todos
   los tenants, como en posta.

## Qué hay que decidir

- Si se acepta, y cómo se llama la división en la plantilla.
- Si la división es una columna de `account` o la guarda una tabla del producto. El ADR-0320 no admite columnas del
  producto en la cuenta, pero esta la lee la plantilla para decidir quién aprueba a quién.
- Si el límite de la división va también en la política RLS o solo en el código, como en presenze.
- Si la edición de permisos entra a la plantilla, y si admite cambios por tenant o por persona, como en servizio.
- Si `approve` y `recover` también se asignan, o siguen solo en el código, como en posta.
