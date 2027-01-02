# ADR-0320 · Un producto con tenants tiene una cuenta por tenant, y la plantilla trae la tabla `tenant`

- **Estado:** Aceptada el 2026-12-22 por el usuario, en el pendiente
  `cuentas-de-un-producto-con-tenants.md` (puntos 1 a 12, y lo que pedía la plantilla: los permisos,
  `approved_at`, las rutas de los tenants y la regla de `postgres.md`). El usuario confirmó también,
  el mismo día: la lista de tenants como un 409 de tipo `tenant-required` que no gasta el código; el
  403 `approval-pending`; rechazar como borrar la cuenta que espera; las rutas `/api/auth/join` y
  `/api/accounts/{id}/approve`; `reset-passkeys <tenant>/<dirección>`; que quien tiene `approve`
  maneje las cuentas aprobadas que alcanza; RLS en `account` y `account_session`, con el alcance de
  plataforma solo para buscar la cuenta antes de saber su tenant; que la plantilla fije el tenant de
  cada transacción; los datos del producto al darse de alta, con una función de `methods.py`; y el
  aviso al aprobar y al rechazar. El 2026-12-23 confirmó que una cuenta sin tenant ve solo las filas
  sin tenant, y que el alta con el enlace fija el tenant del enlace; y confirmó lo que se eligió al
  construirlo: que comprobar que una dirección está libre también cruce los tenants, la política
  única `TENANT` de la migración de las cuentas, que cada petición empiece sin tenant, los nombres
  `approve` y `recover`, el nombre del tenant en `user.name` de la passkey, que deshabilitar un
  tenant cierre las sesiones de sus cuentas y que sus rutas pidan volver a autenticarse, y
  `GET /api/tenants`. El mismo día confirmó el punto 13. Los puntos 4 y 9, para un rol abierto, los
  reemplaza el [ADR-0325](0325-un-tenant-tiene-roles-abiertos-que-entran-sin-aprobacion.md). Que el enlace sea
  uno por tenant, del punto 4, y que los permisos vivan solo en el código los reemplaza el
  [ADR-0349](0349-un-tenant-se-divide-y-los-permisos-de-cada-rol-se-guardan-en-la-base.md). Que solo el superadministrador cree un tenant, del punto 10, y el primer administrador del punto 4, donde el repositorio lo permite, los reemplaza el [ADR-0362](0362-un-tenant-lo-puede-fundar-quien-lo-va-a-administrar-si-el-repositorio-lo-permite.md). Se eligió al construirlo *(propuesta)*: que
  una petición sin sesión compruebe la credencial en el tenant de la cuenta que encontró, y escriba
  los fallos de cada una de varias en su tenant.
- **Fecha:** 2026-12-22
- **Alcance:** [`plataformas/autenticacion.md`](../plataformas/autenticacion.md), «Cuentas»,
  «Sesión» y «Tenants»; [`plataformas/postgres.md`](../plataformas/postgres.md), «Aislamiento por
  tenant»; [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Base de datos»; `plantilla/server/`

## Contexto

`autenticacion.md` y la plantilla suponían un producto sin tenants: el correo y el teléfono
identificaban una cuenta en todo el servidor, y solo el superadministrador creaba cuentas. Ninguno de
los cuatro repositorios con tenants (navetta, posta, presenze y servizio) usaba las cuentas de la
plantilla: cada uno tenía su tabla de cuentas y su sesión, las cuatro con `tenant_id`.

## Decisión

1. Una cuenta por tenant: `account.tenant_id`, nulo en el superadministrador, en otra cuenta de la
   plataforma y en todas las de un producto sin tenants. El correo y el teléfono son únicos por
   `(tenant_id, dirección)` con `NULLS NOT DISTINCT`, y una cuenta sin tenant no comparte dirección
   con una de un tenant.
2. Una sola versión de la cuenta y de la sesión para todo servidor con cuentas. La tabla `tenant`
   existe en todos, vacía en uno sin tenants, con `id`, `name`, `disabled_at`, `created_at` y
   `updated_at`, y la sesión lleva `tenant_id`.
3. El rol es uno de los que declara el repositorio, con sus permisos, y lleva siempre
   `superadmin`, de Canone, y `user`, sin permisos. Canone nombra solo los dos que usa su código, aprobar un alta y recuperar otra cuenta, y
   un rol da o alcanza solo roles cuyos permisos tiene.
4. La gente de un tenant se da de alta con un enlace por tenant, que sirve para cualquiera y no
   vence; verifica su dirección con un código, y la aprueba una cuenta del tenant con el permiso o un
   superadministrador, que le da el rol. El primer administrador de un tenant entra igual, y lo
   aprueba un superadministrador. Un alta en persona, como la estación de presenze, va con un ADR
   del repositorio.
5. Al entrar con contraseña o con el código por SMS, una credencial que coincide en varios tenants
   responde la lista de esos tenants, y el cliente repite con el elegido. La lista va como un
   problema, para que la respuesta que abre la sesión sea una sola. La recuperación es por
   cuenta, con la misma lista.
6. Una cuenta de un tenant con el permiso recupera o cambia la dirección de otra de su tenant, solo
   de quien alcanza su rol, después de volver a autenticarse y con aviso a la dirección vieja.
7. Un dato del producto que vale mientras dura la sesión va en una tabla del producto ligada a la
   sesión. La sesión no lleva columnas del producto.
8. Cada uso del teléfono y del correo sigue fijo, los métodos siguen por pieza y por rol de Canone, y
   un método propio, como la huella, va con un ADR del repositorio.
9. La cuenta que espera su aprobación tiene `approved_at` nulo y no entra; las demás nacen aprobadas.
10. El superadministrador crea, deshabilita y habilita un tenant con rutas de la plantilla.
11. `tenant_id` es nulo solo en una fila de la plataforma, que la política deja ver solo con el
    alcance de plataforma.
12. La cuenta y la sesión llevan RLS, como toda tabla con `tenant_id`. Buscar una cuenta antes de
    saber su tenant, por lo que presenta quien entra, corre con el alcance de plataforma, y la
    transacción sigue con el tenant de la cuenta encontrada. Así, las rutas del administrador de un
    tenant quedan protegidas también por la base. Una cuenta sin tenant ve solo las filas sin
    tenant: el alcance de plataforma queda para el superadministrador, las tareas y esas búsquedas.
    El alta con el enlace fija el tenant del enlace, porque la cuenta que crea es de ese tenant.
13. Las tablas de los autenticadores, la recuperación y los push siguen canónicas, con `tenant_id`
    y RLS: el de su cuenta o su sesión, con una clave foránea compuesta que no lo deja diferir. En
    un producto sin tenants queda nulo, como en la cuenta. Un dato del producto sobre una fila de
    `models/account/` va en una tabla del producto con la misma clave primaria, como el de la
    sesión; un campo que sirve a cualquier producto se agrega a Canone.

## Consecuencias

- Los repositorios sin tenants suman una tabla vacía y dos columnas siempre nulas, con su migración.
- «Aislamiento por tenant» de `postgres.md` deja de pedir `tenant_id` no nulo en toda tabla con
  datos de un tenant.
- Cambiar una dirección o recuperar una cuenta no toca otros tenants, y por eso puede hacerlo el
  administrador del tenant.
- Quien cambia la dirección de otra cuenta puede tomarla. El aviso y el registro de eventos lo
  dejan a la vista, sin impedirlo.
- Los cuatro repositorios con tenants migran sus cuentas y su sesión a las de la plantilla, y lo
  propio de su sesión a una tabla suya.

## Descartado

- **Una cuenta por persona con una pertenencia por tenant:** la cuenta, sin `tenant_id`, no lleva
  RLS, y los datos de la persona quedan compartidos entre negocios.
- **Dos versiones de la cuenta y de la sesión, con tenants y sin ellos:** duplica dos archivos, y
  `verificar.py` y `copiar.py` tendrían que saber el caso de cada repositorio, para ahorrar una tabla
  vacía.
- **Columnas del producto en la sesión, o una columna JSON:** los campos cambian de un producto a
  otro; la sesión dejaría de copiarse igual o la base no comprobaría nada.
- **Sumar a la sesión la sucursal, la terminal, la instalación o la pieza:** ninguna la usa la
  mayoría de los productos, y la sucursal y la terminal son distintas en cada uno.
- **Que un administrador del tenant cree una cuenta con solo la dirección, como el superadministrador
  crea a otro:** el enlace con aprobación es la única forma de entrar a un tenant.
- **Interruptores de cada uso del teléfono y del correo, por tenant o por repositorio:** apagar los
  avisos contradice NIST SP 800-63B-4 §4.6, y por repositorio no lo usa ningún producto.
- **Una tabla de solicitudes hasta la aprobación:** una tabla más, y la persona volvería a verificar
  su dirección al tomar la cuenta.
- **Un tenant «plataforma» para el superadministrador, en lugar de `tenant_id` nulo:** en un producto
  sin tenants, todas las cuentas tendrían ese tenant.
- **Tablas de permisos editables, como presenze:** suma tablas, rutas y pantallas a Canone, y un
  cambio de permisos no pasa por la revisión del código.
- **Que el repositorio declare a mano qué roles aprueban y qué roles da cada uno:** no se deduce de
  los permisos, y hay que mantenerlo cada vez que cambia un rol.
- **La cuenta y la sesión como tablas compartidas, sin RLS:** la búsqueda previa queda igual de
  expuesta, y las rutas del administrador de un tenant quedan sin la barrera de la base. Las cuentas
  de un tenant son datos del tenant.
- **Funciones `SECURITY DEFINER` para cada búsqueda previa:** cierran también esa búsqueda, pero
  suman una función por cada forma de entrar, fuera del ORM.
- **Alcance de plataforma para toda sesión sin tenant:** una cuenta de plataforma que no es
  superadministrador vería todos los tenants, y en un producto sin tenants cada petición cruzaría.
- **Columnas del producto en las tablas de `models/account/`, con un ADR del repositorio:** el
  archivo dejaría de copiarse igual, y la revisión lo marcaría. Al revisar los repositorios, ninguno
  tenía un campo propio en esas tablas; el `app` de la suscripción de banditore sirve a cualquier
  producto y va a Canone.
- **Política que hereda la de la cuenta, sin `tenant_id` en las tablas hijas:** cada fila consulta
  su cuenta, y la regla de `postgres.md` pide `tenant_id` en toda tabla con datos de un tenant.
- **Alcance de plataforma para insertar la cuenta del alta:** la transacción vería todos los tenants
  mientras inserta, y el alcance de plataforma serviría también para escribir.
