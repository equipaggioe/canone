# Un nivel debajo del tenant, y permisos que se asignan

Tema pendiente: **sin decidir**. Lo pidió el desarrollador el 2026-12-29, al responder las preguntas de las
cuentas de navetta, con presenze como modelo, y para todo producto con tenants donde la gente entra con
aprobación.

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
- Que nadie dé un rol con más permisos que el suyo **sí está**: «Un rol da solo roles cuyos permisos tiene», en
  `tenants.grants`, y `reaches` lo pide también para cambiar o deshabilitar a alguien. Le falta el nivel: un rol de
  una empresa daría uno del transportista si tuviera todos sus permisos.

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

## Qué se propone

### Quién acepta y da roles

| Quién | A quién | Qué roles da |
| :--- | :--- | :--- |
| Superadministrador | A cualquiera | Cualquiera |
| Quien tiene `approve` en todo el tenant | A la gente del tenant y de sus divisiones | Los de su nivel y los de abajo, sin más permisos que el suyo |
| Quien tiene `approve` en una división | A la gente de su división | Los de su nivel, sin más permisos que el suyo |

1. Cada rol es de un nivel: la plataforma, el tenant o la división. La cuenta lleva su división, nula en un rol del
   tenant. Un rol de división sin ella responde 403.
2. El enlace es del tenant o de una división, y la cuenta que nace de él queda ahí. Quien se da de alta no la
   elige, y quien acepta elige el rol.
3. Se da un rol, y se cambia, se recupera o se deshabilita a quien lo tiene, solo si no tiene más permisos ni un
   nivel más amplio que el propio. Es la regla de presenze. Quien tiene los mismos permisos sí puede dar su propio
   rol: un administrador nombra a otro.
4. `approve` y `recover` alcanzan lo mismo que la cuenta que los tiene: su división o todo el tenant.
5. Un rol de `OPEN_ROLES` sigue entrando sin aprobación.

### Dónde viven los permisos

| Forma | A favor | En contra |
| :--- | :--- | :--- |
| En el código, como hoy en Canone | Cada cambio pasa por la revisión | Cambiar lo que hace un gerente pide un release |
| Tabla con todos los pares, como presenze y navetta | Se cambia desde una pantalla | El seeder corre en cada despliegue. En presenze borra lo que se cambió a mano (su ADR-0013), y en navetta devuelve lo que se quitó |
| **Tabla con solo lo que cambia**, como posta | Se cambia desde una pantalla, el despliegue no la toca, y un permiso nuevo llega con su valor de fábrica | Los permisos de un rol salen de sumar dos fuentes |

**Recomendación:** la tercera. Los roles y los permisos siguen siendo enums del código, `PERMISSIONS` dice con qué
empieza cada rol, y `role_permission` guarda lo que el superadministrador cambia desde el panel, igual para todos
los tenants. Lleva tres reglas:

1. Cada permiso declara en qué niveles vale, y el servidor no lo da ni lo acepta fuera de ellos, como en presenze.
   Sin eso, un clic en el panel le da a un rol de empresa algo que afecta a todo el tenant.
2. El administrador de cada nivel tiene siempre los permisos de los roles que nombra: un cambio que rompe eso se
   rechaza, como en posta. Sin eso, dejaría de poder nombrarlos.
3. `approve` y `recover` se asignan como los demás, para que Recursos Humanos acepte gente, y el administrador de
   cada nivel no los pierde. En posta siguen solo en el código.

### Dónde vive la división

| Forma | A favor | En contra |
| :--- | :--- | :--- |
| **Una tabla de la plantilla**, como `tenant`: `id`, `tenant_id`, `name` y `disabled_at`, y `account` la nombra | El enlace, la lista, la aprobación y el límite quedan en los archivos canónicos | Un producto que no divide sus tenants la lleva vacía. En los demás, `company` o `location` dejan ahí el nombre y guardan lo suyo en una tabla propia |
| Una tabla del producto, y funciones de `methods.py` que la consultan | No cambia ninguna tabla | Cada producto escribe un límite de seguridad, y la base no comprueba que la división sea del tenant |

**Recomendación:** la primera. El límite de las cuentas va en los servicios canónicos, y el de las tablas del
producto, en su código, como en presenze: muchas llegan a la división por otra tabla, y varias son de todo el
tenant. La política RLS sigue siendo la del tenant.

## Qué hay que decidir

- Si se acepta, y cómo se llama la división en la plantilla.
- Las dos recomendaciones: la tabla con solo lo que cambia, y la división como tabla de la plantilla.
- Qué hace servizio, donde el administrador también ajusta los permisos de su tenant y de cada persona (su
  ADR-0027): si queda como diferencia suya o cambia.
- Una persona que administra dos divisiones sin administrar el tenant. Con una división por cuenta no se puede, y
  presenze lo tiene abierto en `docs/planes/alcance_por_empresa.md`, sección 8.
