# ADR-0325 · Un tenant tiene roles abiertos, que entran sin aprobación

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, en sus puntos 1 y 2. Se eligió al
  construirlo *(propuesta)*: las dos rutas del punto 3, el 422 a un rol que no es abierto y que un rol
  abierto no tenga permisos. El punto 4 lo reemplaza el
  [ADR-0351](0351-una-invitacion-crea-la-cuenta-cuando-la-persona-acepta.md)
- **Fecha:** 2026-12-24
- **Alcance:** [`plataformas/autenticacion.md`](../plataformas/autenticacion.md), «Tenants», y
  `plantilla/server/`

## Contexto

El [ADR-0320](0320-un-producto-con-tenants-tiene-una-cuenta-por-tenant-y-la-plantilla-trae-la-tabla-tenant.md)
tomó de presenze que la gente de un tenant se da de alta con un enlace y espera una aprobación. En
presenze esa gente es el personal. La regla quedó escrita para toda cuenta de un tenant, y alcanzaba
también a sus clientes: en posta, quien descarga la app para mandar un paquete habría esperado a que
alguien lo aprobara.

## Decisión

1. El repositorio declara en `OPEN_ROLES` de `methods.py` los roles que entran sin aprobación. La
   plantilla lo trae vacío, y un producto que no lo llena sigue igual.
2. Quien se da de alta con el enlace y pide un rol abierto verifica su dirección con el código, nace
   aprobado con ese rol y entra en el momento. Los demás esperan la aprobación.
3. El alta con un rol abierto tiene sus rutas, `POST /api/auth/join/cookie` y
   `POST /api/auth/join/token`, que responden con la sesión: un solo código crea la cuenta y la abre.
   Existen solo con algún rol abierto, y otro rol responde 422.
4. Un rol abierto no tiene permisos: nadie se da a sí mismo un rol que maneja el tenant.

## Consecuencias

- El enlace sigue siendo uno por tenant: la pieza que da de alta pide el rol, no el enlace.
- Un repositorio con tenants agrega `OPEN_ROLES` a `methods.py` y a la llamada de `api_router` en
  `main.py`.

## Descartado

- **Que cada tenant elija si aprueba.** Suma configuración y no separa a los clientes del personal.
- **Que todos entren, sin permisos hasta que alguien les dé un rol.** Cambia el alta del personal, y
  un desconocido queda dentro del tenant.
- **Una sola ruta que responde con sesión o sin ella según el rol.** El cliente no sabría por el
  contrato qué respuesta recibe.
