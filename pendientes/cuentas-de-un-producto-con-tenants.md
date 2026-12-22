# Las cuentas de un producto con tenants y los métodos de acceso opcionales

Tema pendiente: **por decidir**. Las recomendaciones de abajo son propuestas, ninguna está confirmada.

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
| 1 | El correo y el teléfono son de una sola cuenta en todo el servidor | a) Mantenerla y agregar una **pertenencia por tenant**: tabla canónica con `tenant_id`, el rol del producto y RLS · b) Una opción de cuentas por tenant, como el ADR-0046 de presenze · c) Que cada producto lo resuelva | **a)**. La persona tiene una cuenta, con su passkey y su contraseña, y pertenece a varios tenants. La b) obliga a elegir el tenant al entrar y a tratar aparte al superadministrador. Resuelve la C6 de presenze (la misma dirección en dos negocios) |
| 2 | El rol es de la cuenta (`SUPERADMIN` o `USER`) | a) Dejarlo para la plataforma y poner el rol del producto en la pertenencia · b) Roles del producto en la cuenta | **a)**, por el punto 1 |
| 3 | Una cuenta no tiene nombre de usuario | Mantener · Volverlo opcional | **Mantener**. Presenze ya lo quitó (Q77); en Posta solo lo usan los empleados |
| 4 | Quién da de alta: registro abierto, o solo el superadministrador | a) Que **un rol del producto dé de alta en su tenant**, por el mismo camino que el superadministrador (la persona toma la cuenta con el código de recuperación) · b) Mantener | **a)**. Lo necesitan presenze (C4) y Posta, y probablemente navetta y servizio |
| 5 | La recuperación y el cambio de teléfono o correo de otra cuenta, solo por el superadministrador | a) Mantener · b) Permitirlo a un administrador del tenant (presenze, Q70) | **a)**. Con el punto 1, un administrador que cambia el teléfono de alguien le toma la cuenta en los demás tenants. Lo que sí puede hacer es quitarle la pertenencia |
| 6 | Los métodos: los del producto, y `USER_METHODS` para quien no es superadministrador | a) Mantener · b) Una opción de **métodos por rol del producto** | **b), como opción**. Ejemplo: el personal entra solo con contraseña, para que quien duplique su chip no entre con un código por SMS. Falta definir qué pasa con una cuenta que tiene roles distintos en dos tenants: propuesta, los métodos del rol más exigente |
| 7 | Solo existen la passkey, la contraseña y el código por SMS | a) Mantener · b) Un **punto de extensión** para métodos del producto (C5 de presenze, la huella) | **b), como opción** |
| 8 | La sesión no lleva datos del producto | a) Documentar el patrón: una tabla del producto ligada al id de la sesión, que se borra con `closing` · b) Columnas de producto en la sesión | **a)**. Cubre la terminal de presenze y la sucursal de Posta sin tocar la tabla canónica |
| 9 | Las cuentas viven en `models/account/`, canónico (C1 de presenze) | Mantener · Permitir la tabla del producto | **Mantener**. Con los puntos 1 y 2 ya no hace falta |
| 10 | Cada uso del teléfono y del correo (identificar, recuperar, avisar) está fijo (C3 de presenze) | Mantener · Volverlos configurables | **Mantener**. Con el punto 1, configurarlo por tenant pierde sentido. Si presenze lo necesita, es suyo |
| 11 | La sesión vence a los 30 días sin uso | Mantener · Duración elegible | **Mantener** |
| 12 | Contraseña de 8 caracteres como mínimo, lista de bloqueo, bloqueo por intentos, passkey solo del superadministrador | Mantener | **Mantener** |

## Lo que ya es opcional

| Preferencia | Hoy en canone |
| :--- | :--- |
| Código por SMS en las apps | Opcional: cada producto elige sus métodos y cada pieza ofrece los suyos (`METHODS`, `USER_METHODS`) |
| Passkey o no | Opcional |
| Registro abierto o cerrado | Opcional (`OPEN_REGISTRATION`) |
| Métodos por rol del producto | Falta (punto 6) |
| Métodos propios del producto | Falta (punto 7) |

## Después de decidir

1. Se escribe en `autenticacion.md` una sección para el producto con tenants, y la plantilla suma la pertenencia.
2. Cada repositorio con tenants se ajusta a lo que canone decida: Posta (C2 de su `canone.md`), presenze (C1 a C6 de su `alineacion_con_canone.md`), navetta y servizio.
3. [plantilla-de-autenticacion.md](plantilla-de-autenticacion.md) se revisa contra el resultado, y [ADR-0276](../adr/0276-un-producto-con-tenants-los-guarda-en-tablas-compartidas-con-rls-y-el-duenio-las-cruza.md), que sigue en propuesta, se confirma o se corrige.
