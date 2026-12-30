# ADR-0349 · Un tenant se divide, y los permisos de cada rol se guardan en la base

- **Estado:** Aceptada el 2026-12-29 por el desarrollador, en los puntos 1 a 5. Se eligió al construirlo
  *(propuesta)*: los puntos 6 a 9
- **Fecha:** 2026-12-29
- **Alcance:** [`plataformas/autenticacion.md`](../plataformas/autenticacion.md), «Cuentas», «Divisiones»,
  «Roles y permisos» y «Tenants»; [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Permisos» y
  «Seeders»; [`plataformas/postgres.md`](../plataformas/postgres.md), «Aislamiento por tenant»;
  `plantilla/server/`

## Contexto

Las cuentas llegaban hasta el tenant
([ADR-0320](0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md)):
un enlace por tenant, y quien tenía `approve` alcanzaba a toda su gente. Tres de los cuatro productos con
tenants los dividen, en empresas o en sucursales, y cada división tiene quien maneja a su gente y no puede ver
a la de las demás.

Los permisos de cada rol estaban fijos en `PERMISSIONS`. El ADR-0320 descartó guardarlos en una tabla porque
suma rutas y pantallas, y porque un cambio no pasa por la revisión del código. Los cuatro productos con tenants
los guardaban en una tabla de todas formas: el dueño del producto los cambia sin esperar una versión.

## Decisión

1. Los permisos de cada rol se guardan en la base, en `role_permission`, iguales para todos los tenants. Los
   cambia un superadministrador desde el panel.
2. `PERMISSIONS` dice con qué empieza cada rol. Un seeder lo escribe una sola vez, con la tabla vacía, y ningún
   despliegue posterior lo repite.
3. Nadie da un rol con un permiso que el suyo no tiene, ni alcanza a quien lo tiene. Dos roles se comparan por
   sus permisos y no por una jerarquía: si a cada uno le falta un permiso del otro, ninguno da ni alcanza al
   otro, aunque estén al mismo nivel.
4. El enlace del alta es de un tenant o de una de sus divisiones, y ya la trae. La cuenta queda en ella, y quien
   la aprueba elige el rol.
5. Quien es de una división maneja solo a la gente de esa división; quien es de todo el tenant, a la de todas; y
   el superadministrador, a cualquiera.
6. La división es una tabla de la plantilla, `division`, como `tenant`, y `account.division_id` la nombra con una
   clave compuesta que no la deja ser de otro tenant. Lo demás de la división va en una tabla del producto, que
   también pone las rutas que la crean.
7. El producto declara en `DIVISION_ROLES` qué roles son de una división, y en `DIVISION_PERMISSIONS`, qué
   permisos valen dentro de ella. Los demás alcanzan a todo el tenant, y ningún rol de división los tiene, ni con
   una fila que lo diga.
8. Una dirección retenida la libera solo quien es de todo el tenant: la fila no dice de qué división era.
9. `GET /api/account` responde los permisos, el tenant y la división de la cuenta: con los permisos en la base,
   un cliente no los deduce del rol.

## Consecuencias

- Un rol o un permiso que llega en una versión posterior empieza sin asignar, y lo asigna un superadministrador.
- Darle a un rol un permiso que otro no tiene le quita a ese otro la posibilidad de darlo. El superadministrador
  siempre puede.
- `Permission` es un solo enum, que el repositorio completa con los suyos como `Role`: la tabla lo comprueba con
  su `CHECK`.
- `holds`, `grants` y `reaches` pasan de `services/tenants.py` a `services/roles.py`, y leen la base.
- Un repositorio sin tenants suma dos tablas, `division`, vacía, y `role_permission`, y una columna siempre nula.
- Una persona que maneja dos divisiones sin manejar el tenant no cabe en una cuenta. Ningún producto lo pide.
- Reemplaza, del ADR-0320, que los permisos vivan solo en el código, y que el enlace sea uno por tenant.

## Descartado

- **Guardar en la tabla solo lo que cambia, sobre los valores del código:** los permisos de un rol salen de sumar
  dos fuentes. Con el seeder que corre una vez, la tabla es la única.
- **Un seeder que en cada despliegue escribe lo que falta, o deja la tabla como el código:** lo primero devuelve
  un permiso que se quitó, y lo segundo borra lo que se cambió.
- **Permisos por tenant o por persona:** el mismo rol haría cosas distintas en cada lugar. Un producto que lo
  necesita lo agrega con un ADR suyo.
- **Un número de jerarquía en cada rol:** dos roles al mismo nivel con permisos distintos se darían permisos que
  no tienen.
- **La división como tabla del producto, con funciones que la plantilla llama:** cada producto escribiría un
  límite de seguridad, y la base no comprobaría de qué tenant es.
- **La división en la política RLS:** muchas tablas llegan a ella por otra, y varias son de todo el tenant. El
  límite de la base sigue siendo el tenant.
