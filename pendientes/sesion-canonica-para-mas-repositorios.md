# La sesión canónica para más repositorios

Tema pendiente: **por decidir**. Revisar la sesión canónica, `models/account/account_session.py` de
la plantilla del servidor, para que la usen más repositorios.

## Estado (verificado 2026-12-22)

| Repositorio | Su sesión | Lo que la separa de la canónica |
| :--- | :--- | :--- |
| banditore, equipaggio, percorso, raccolta | La canónica, sin editar | Nada. banditore guarda la jornada del vendedor en `vendor_shift`, ligada a la sesión |
| navetta | `user_session` propia | `tenant_id`; `device_id`, texto que manda el cliente; `closed_at`: marca la sesión cerrada en lugar de borrarla |
| posta | `account_session` propia | `tenant_id`; `app` (`operations`, `customer`, `web`, `panel`); `branch_id`, la sucursal del empleado (EM-01); `device` |
| presenze | `user_session` propia | `tenant_id`; `terminal_id`, `branch_bound` y `offline_at`, de su estación |
| servizio | `session` propia | `tenant_id`. Además, su terminal es su propia sesión: guarda los secretos de refresco y entra sin persona |
| vettore | `auth_session` propia | `device_id`, clave foránea a su tabla `device`, con sus llaves de cifrado |
| cadenza, concordia | No tienen sesión: usan `refresh_token` | Otro modelo: una fila por token de refresco, con `jti` o su hash, `revoked_at` y el token que lo reemplazó |

Lo que ya está decidido en el [ADR-0320](../adr/0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md):

- La sesión canónica suma `tenant_id`, nulo en un producto sin tenants y en la sesión del superadministrador (punto 2).
- Un dato del producto que vale mientras dura la sesión va en una tabla del producto ligada a la sesión, como `vendor_shift`; un campo entra a la sesión canónica solo si es un concepto que canone define y que usa la mayoría de los productos (punto 7).

## Qué hay que decidir

Por cada diferencia de la tabla que no cubren esos dos puntos, si la sesión canónica cambia para cubrirla o si el repositorio se adapta, con el objetivo de que la canónica alcance a más repositorios:

1. Reconocer la misma instalación entre sesiones (`device_id` de navetta, `x-installation-id` de presenze): si canone le da un uso, como que entrar de nuevo desde la misma instalación cierre la sesión anterior de esa instalación.
2. La pieza que abrió la sesión (`app` de Posta): si la sesión la guarda, en lugar de leerla del `user_agent`.
3. Cerrar marcando o borrando (`closed_at` de navetta).
4. Una terminal que es su propia sesión, sin persona (servizio), frente a una que liga las sesiones de las personas (presenze).
5. Los repositorios con `refresh_token` (cadenza, concordia): qué les impide pasar a la sesión canónica.

Falta leer la `arquitectura/` y los ADR de cada repositorio para saber por qué eligió lo suyo antes de recomendar.
