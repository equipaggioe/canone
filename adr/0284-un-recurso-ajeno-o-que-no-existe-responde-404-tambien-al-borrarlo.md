# ADR-0284 · Un recurso ajeno o que no existe responde 404, también al borrarlo

- **Estado:** Aceptada el 2026-12-09 por el desarrollador. El punto 4 es *(propuesta)*
- **Fecha:** 2026-12-09
- **Alcance:** «Permisos» de `fastapi.md`, «Reintentos» de `transversal.md`, y la plantilla de `server/`

## Contexto

`fastapi.md` pide una sola consulta filtrada por el usuario, y que un recurso ajeno responda 404,
como si no existiera. banditore, al cumplirla, encontró tres huecos:

- Nada decía qué responde un `DELETE` de un recurso que no existe. banditore respondía 204 en
  alertas, seguimientos y productos, y 404 en el resto, así que borrar uno ajeno con 204 o con 404
  delataba si existía.
- Un `PUT` que crea con el uuid del cliente, sobre el id de un recurso ajeno, choca con la clave
  primaria. Sin distinguir ese choque, acaba en el 409 de una restricción única o en un 500.
- La plantilla buscaba passkeys y sesiones por id y comparaba el dueño después, y vincular una
  passkey con el id de la de otra cuenta respondía 409.

## Decisión

1. Un `DELETE` de un recurso que no existe, que ya se borró o que es de otro usuario responde 404,
   también el repetido. RFC 9110 §9.2.2 pide el mismo efecto, no la misma respuesta. El cliente
   toma ese 404 como hecho.
2. Un `PUT` con el id de un recurso ajeno responde 404 y no lo toca. Su diferencia con el 201 de un
   id libre se acepta, porque un uuid v4 no se adivina.
3. La plantilla cumple la regla en passkeys y sesiones: vincular una passkey con el id de la de otra
   cuenta responde 404.
4. *(propuesta)* `services/rows.py`, canónico de todo servidor, da `of_another`, que reconoce el
   choque con la clave primaria por el nombre de la restricción. `account.passkey_of` y
   `sessions.session_of` buscan con la consulta filtrada.

## Consecuencias

- Un cliente que borra acepta el 404 como «ya no está»; sin eso, el reintento de un `DELETE` que sí
  llegó le mostraría un error.
- Un repositorio que crea recursos con `PUT` atrapa el `IntegrityError` y responde 404 cuando
  `rows.of_another` lo reconoce, antes de su propio 409.

## Descartado

- Responder 204 a todo `DELETE` sin recurso: un 204 dice que se borró algo que nunca estuvo, y
  dejaba a unos `DELETE` distintos de los demás.
- Que el servidor genere los ids con `POST` para ocultar el id ajeno: rompe el `PUT` idempotente
  con el uuid del cliente de «Reintentos».
