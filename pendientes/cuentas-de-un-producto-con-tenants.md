# Las cuentas de un producto con tenants y los métodos de acceso opcionales

Tema pendiente: **decidido, sin escribir en canone**. El usuario confirmó los doce puntos el 2026-12-22; falta lo de «Después de decidir».

## Estado (verificado 2026-12-22)

[autenticacion.md](../plataformas/autenticacion.md) y `plantilla/server/src/app/models/account/` suponen un producto sin tenants: el correo y el teléfono identifican una cuenta en todo el servidor, la cuenta no tiene nombre de usuario, `models/account/` se copia sin editar y solo el superadministrador crea cuentas.

| Repositorio | Tenants | Cuentas |
| :--- | :--- | :--- |
| banditore, equipaggio, percorso, raccolta | No | La plantilla de canone |
| navetta, posta, presenze, servizio | Sí | Propias, ninguna usa la plantilla |

Ningún producto con tenants usa la plantilla de cuentas. Lo que choca:

- **Presenze** tiene un `user` por tenant, con correo y teléfono únicos por tenant (su ADR-0046), huella como método propio y alta de cuentas por un administrador. Sus correcciones C1 a C6 están en `docs/planes/alineacion_con_canone.md` de presenze.
- **Posta** necesita un teléfono que pueda repetirse entre paqueterías (CL-01), empleados con usuario, la sucursal en la sesión (EM-01) y cuentas sin tenant (el superadministrador). Es la C2 de `docs/planes/canone.md` de Posta.
- **Navetta** y **servizio** no se midieron contra estas reglas.

## Qué hay que decidir

Cada regla, con sus opciones y la recomendación (propuesta).

| # | Regla de canone hoy | Opciones | Recomendación |
| :--- | :--- | :--- | :--- |
| 1 | El correo y el teléfono son de una sola cuenta en todo el servidor | — | **Decidido (usuario, 2026-12-22):** una cuenta por tenant. La tabla canónica de la cuenta, la misma en todos los repositorios, lleva `tenant_id` nulo. El correo y el teléfono son únicos por `(tenant_id, dirección)`, con `NULLS NOT DISTINCT`, y la dirección de una cuenta sin tenant no se repite en ningún tenant. Sin tenant van solo el superadministrador y otra cuenta de plataforma que el producto necesite; en un producto sin tenants, todas, y queda una cuenta por persona. La tabla `tenant` es canónica, existe en todos los repositorios (vacía en uno sin tenants) y lleva solo `id`, `name`, `disabled_at`, `created_at` y `updated_at`: un tenant deshabilitado no deja entrar a sus cuentas. Lo demás que hoy tienen los repositorios en `tenant` va en la tabla de lo que es: la configuración, el cobro, los archivos. La sesión canónica lleva también `tenant_id`, nulo en los mismos casos que la cuenta. Al entrar con una credencial que coincide en varios tenants, el servidor la verifica y lista solo esos tenants; esa búsqueda, y la de la recuperación, son las únicas con `app.scope = 'platform'`. Con passkey no hay lista: cada cuenta tiene la suya, y su nombre lleva el del tenant. La recuperación es por cuenta, con la misma lista. El alta con el link crea la cuenta en ese tenant, y el «ya existe» solo mira ese tenant. Se descartó la pertenencia por tenant: la cuenta, sin `tenant_id`, no lleva RLS y comparte los datos de la persona entre negocios |
| 2 | El rol es de la cuenta (`SUPERADMIN` o `USER`) | a) `role` canónico (`superadmin` o `user`) y el rol del producto en una tabla del producto · b) Una sola columna `role` con todos los roles: `superadmin` canónico y los del producto, que el repositorio declara en un archivo suyo, como `METHODS` en `methods.py` | **Decidido (usuario, 2026-12-22): b).** La columna es texto, el servidor la valida contra los roles que declara el repositorio, y `models/account/` se sigue copiando sin editar. Sin tenants, los roles son `superadmin` y `user`, como hoy |
| 3 | Una cuenta no tiene nombre de usuario | Mantener · Volverlo opcional | **Decidido (usuario, 2026-12-22): mantener**. Presenze ya lo quitó (Q77); en Posta solo lo usan los empleados |
| 4 | Quién da de alta: registro abierto, o solo el superadministrador | — | **Decidido (usuario, 2026-12-22):** la gente de un tenant se da de alta sola con un link y escribe sus datos, y la aprueba alguien con el permiso, como en presenze (Q69, Q73). El link es uno por tenant, sirve para cualquiera y no vence: la aprobación filtra. Quien se da de alta prueba con un código que el correo o el teléfono es suyo, antes de la aprobación. El link lleva solo el tenant, y el rol lo elige quien aprueba, al aprobar. Un rol solo da roles cuyos permisos ya tiene (como el ADR-0071 de presenze). Los datos de la persona, si el producto los pide, los escribe ella al darse de alta. El superadministrador da de alta en un tenant como cualquier administrador del tenant, con el link y la aprobación, no como crea a otro superadministrador. No hay otra forma de dar de alta en un tenant. El primer administrador de un tenant nuevo se da de alta con el mismo link, y lo aprueba el superadministrador con el rol de administrador del tenant (como el Q103 de presenze). Un alta en persona, como la estación de presenze (Q69), la lleva el repositorio con un ADR propio |
| 5 | La recuperación y el cambio de teléfono o correo de otra cuenta, solo por el superadministrador | a) Mantener · b) Permitirlo a un administrador del tenant, sobre las cuentas de su tenant (presenze, Q70) | **Decidido (usuario, 2026-12-22): b).** El administrador de un tenant recupera o cambia el correo o el teléfono de otra cuenta, con estos límites: solo cuentas de su tenant, solo de quien alcanza su rol (la regla del punto 4), con un permiso del producto, volviendo a autenticarse y con aviso a la dirección vieja. Se acepta que quien cambia la dirección puede tomar la cuenta: el aviso y el registro de eventos lo dejan a la vista, sin impedirlo |
| 6 | Los métodos: los del producto, y `USER_METHODS` para quien no es superadministrador | — | **Decidido (usuario, 2026-12-22): mantener, sin métodos por rol.** Por dispositivo ya lo cubre canone: cada pieza ofrece los métodos que elige su repositorio. Un dispositivo registrado que acepta solo ciertos métodos, como las terminales de presenze (su ADR-0039), va con un ADR del repositorio. Rechazar un método por la pieza que llama no protege: la pieza sale del `User-Agent` |
| 7 | Solo existen la passkey, la contraseña y el código por SMS | a) Mantener · b) Un **punto de extensión** para métodos del producto (C5 de presenze, la huella) | **Decidido (usuario, 2026-12-22):** ni opción ni punto de extensión en canone. Un repositorio con un método propio, como la huella de presenze, lo lleva con un ADR propio: depende de su terminal y su lector, y solo lo usa un producto |
| 8 | La sesión no lleva datos del producto | a) Una tabla del producto ligada a la sesión · b) Columnas del producto en la sesión canónica | **Decidido (usuario, 2026-12-22): a).** Un dato del producto que vale mientras dura la sesión va en una tabla del producto cuya clave primaria es `session_id`, con clave foránea a la sesión y borrado en cascada, como `vendor_shift` de banditore; `closing` hace lo demás que pida el cierre. Sus campos cambian de un producto a otro, así que no son canónicos y la sesión canónica no los lleva: solo suma `tenant_id` (punto 1). Ejemplos: `branch_session` de Posta, `terminal_session` de presenze y `device_session` de vettore. Un campo entra a la sesión canónica solo si es un concepto que canone define y que usa la mayoría de los productos |
| 9 | Las cuentas viven en `models/account/`, canónico (C1 de presenze) | Mantener · Permitir la tabla del producto | **Decidido (usuario, 2026-12-22): mantener**. Con `tenant_id` en la cuenta canónica (punto 1) y los roles del producto (punto 2), presenze no necesita tabla propia |
| 10 | Cada uso del teléfono y del correo (identificar, recuperar, avisar) está fijo (C3 de presenze) | a) Fijo · b) Por tenant · c) Por repositorio | **Decidido (usuario, 2026-12-22): a), mantener.** El teléfono y el correo identifican, recuperan y avisan, sin interruptores. Por repositorio no lo usa ningún producto, y por tenant solo lo pide presenze, por empresa. Un repositorio que quiera elegir un uso, como presenze con sus `contact.*`, se aparta con un ADR propio, que no apaga los avisos (NIST SP 800-63B-4 §4.6). Si otro producto lo necesita, se sube a canone como opción |
| 11 | La sesión vence a los 30 días sin uso | Mantener · Duración elegible | **Decidido (usuario, 2026-12-22): mantener** |
| 12 | Contraseña de 8 caracteres como mínimo, lista de bloqueo, bloqueo por intentos, passkey solo del superadministrador | Mantener | **Decidido (usuario, 2026-12-22): mantener** |

## Lo que ya es opcional

| Preferencia | Hoy en canone |
| :--- | :--- |
| Código por SMS en las apps | Opcional: cada producto elige sus métodos y cada pieza ofrece los suyos (`METHODS`, `USER_METHODS`) |
| Passkey o no | Opcional |
| Registro abierto o cerrado | Opcional (`OPEN_REGISTRATION`) |
| Métodos por rol del producto | Falta (punto 6) |
| Métodos propios del producto | Falta (punto 7) |

## Después de decidir

1. **Hecho (2026-12-22):** «Tenants» de `autenticacion.md`, el rol con sus permisos y los datos del producto en la sesión en «Cuentas» y «Sesión», «Aislamiento por tenant» de `postgres.md`, el [ADR-0320](../adr/0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md), y la plantilla del servidor con sus pruebas (`tests/test_tenants.py`). **Falta:**
   **Hecho (2026-12-23):** RLS en `account` y `account_session` con la política `TENANT`, el tenant de cada transacción (`services/scope.py`), las pruebas de `postgres.md`, los datos del producto al darse de alta (`JoinData` y `joined` de `methods.py`), el aviso al aprobar y al rechazar, y que quien tiene `approve` maneje las cuentas que alcanza. **Falta:**
   - **El arranque que se niega con un rol que cruza la política** (`postgres.md`): el servidor no comprueba al arrancar que su rol no sea dueño, superusuario ni `BYPASSRLS`. La prueba sí lo comprueba. El CI y una prueba de telemetría conectan como `postgres` y bajan al rol de la app con `SET ROLE`, así que esa comprobación pide cambiar antes sus credenciales.
   - **Las tablas hijas de la cuenta sin `tenant_id`:** `passkey`, `password`, `phone`, `push_fid`, `push_subscription`, `recovery`, `recovery_address` y `recovery_code` guardan datos de cuentas de un tenant sin `tenant_id` ni RLS, y `postgres.md` pide `tenant_id` en toda tabla con datos de un tenant. Sin decidir.
2. Cada repositorio con tenants se ajusta a lo que canone decida, desde su propio repositorio (lo hace el usuario): Posta (C2 de su `canone.md`), presenze (C1 a C6 de su `alineacion_con_canone.md`), navetta y servizio.
3. [plantilla-de-autenticacion.md](plantilla-de-autenticacion.md) se revisa contra el resultado, y [ADR-0276](../adr/0276-un-producto-con-tenants-los-guarda-en-tablas-compartidas-con-rls-y-el-duenio-las-cruza.md), que sigue en propuesta, se confirma o se corrige.
