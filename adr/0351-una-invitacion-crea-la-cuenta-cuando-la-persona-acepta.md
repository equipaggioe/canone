# ADR-0351 · Una invitación crea la cuenta cuando la persona acepta

- **Estado:** Aceptada el 2026-12-30 por el desarrollador, en los puntos 1 a 6. Se eligió al construirlo
  *(propuesta)*: los puntos 7 a 10
- **Fecha:** 2026-12-30
- **Alcance:** [`plataformas/autenticacion.md`](../plataformas/autenticacion.md), «Código por SMS»,
  «Divisiones», «Invitaciones», «Roles y permisos», «Superadministrador» y «Tenants»; `plantilla/server/`

## Contexto

La gente de un tenant entraba solo con su enlace, y alguien la aprobaba una por una. Quien ya tiene los datos de su
gente no podía darla de alta: crear la cuenta de otra persona era solo del superadministrador
([ADR-0249](0249-el-superadministrador-crea-las-cuentas-y-cambia-su-rol-y-el-registro-abierto-es-una-opcion.md)), y la
cuenta existía desde antes de que su titular contestara. Con un teléfono mal escrito, esa cuenta era de un extraño.

Un rol abierto entraba sin aprobación, pero sin permisos
([ADR-0325](0325-un-tenant-tiene-roles-abiertos-que-entran-sin-aprobacion.md)): no servía a un producto cuyo cliente
necesita ver algo del tenant.

Cada IP pedía hasta 10 SMS por hora, contando los de todos los números. La gente de una empresa comparte la IP de su
red: el número 11 que entraba en la misma hora se quedaba sin código.

## Decisión

1. Quien puede aprobar invita, y eso ya es aprobar. La cuenta nace cuando la persona acepta; antes solo hay una
   invitación.
2. El enlace es personal y de un solo uso, y verifica la dirección: quien acepta no la escribe, ni un código.
3. El producto puede pedir un dato que solo sabe la persona, y compararlo. La quinta respuesta equivocada bloquea la
   invitación.
4. La invitación reemplaza la creación de cuentas por el superadministrador. Hay un solo modo de dar de alta a otra
   persona.
5. Un rol abierto puede tener permisos, nunca `approve` ni `recover`, y cada división decide si lo admite sin
   aprobación. Empieza cerrada.
6. Se quita el límite de SMS por IP, y ponerle otro teléfono a una cuenta cierra sus sesiones.
7. Ponerle otro correo también las cierra.
8. El enlace vale 7 días, y su token va en el fragmento de la URL, que no llega al registro de ningún servidor.
9. Una dirección tiene una sola invitación por tenant, y su mensaje cuenta en los límites de los códigos.
10. Quien entra con un rol abierto escribe sus propios datos, `OpenJoinData`, que pueden ser menos que los de quien
    espera la aprobación.

## Consecuencias

- `PUT /api/accounts/{id}` y el aviso `account_created` ya no existen.
- La tabla `invitation` guarda datos de quien todavía no tiene cuenta, hasta que acepta o la anulan.
- Sin el límite por IP, quien tiene un enlace de alta puede pedir SMS a muchos números hasta agotar el límite del
  producto en Equipaggio. En esa hora nadie de ese producto recibe un código.
- Cualquiera con el enlace de una división abierta recibe los permisos del rol abierto. El producto los elige sabiéndolo.
- Una cuenta a la que se le cambia la dirección conserva sus passkeys y su contraseña: solo se cierran sus sesiones.

## Descartado

- **Crear la cuenta al invitar, sin tabla nueva**, como en el ADR-0249: deja cuentas sin titular, y corregir una
  dirección obliga a cerrar lo que un extraño haya abierto.
- **Un código en el mensaje de la invitación:** dura 10 minutos, y la persona puede leerlo días después.
- **Un QR entregado en persona:** hay que imprimirlo o mostrarlo.
- **Un límite de SMS por enlace o por cuenta, en lugar del de IP:** frena un alta grande, y Equipaggio ya limita el
  total del producto.
- **Una cuenta en dos divisiones:** ningún producto lo pide.
