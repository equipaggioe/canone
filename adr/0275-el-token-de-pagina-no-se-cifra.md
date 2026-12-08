# ADR-0275 · El token de página no se cifra, y `page_token_key` desaparece

- **Estado:** Aceptada el 2026-12-08 por el desarrollador, que eligió quitar el cifrado en Canone
  entre eso y que solo posta se apartara. Reemplaza el punto 6 del ADR-0053
- **Fecha:** 2026-12-08
- **Alcance:** `transversal.md`, `fastapi.md`, `plantilla/server/` y los workflows y pruebas que
  escribían la credencial

## Contexto

El ADR-0053 cifró el `pageToken` con Fernet y la clave `PAGE_TOKEN_KEY`, porque AIP-158,
*Opacity*, pide que el cliente no pueda leer el token: si puede, depende de su formato, y el
servidor ya no puede cambiarlo sin romperle. Base64 no le basta.

Ese riesgo es el de una API pública con clientes de terceros. Aquí los clientes se generan del
`openapi.json` del mismo repositorio y se publican con el servidor, y ninguno arma un token. Lo que
guarda el token, la columna y el `id` del último elemento y los filtros, ya viaja en la respuesta y
en la petición. Un token cambiado a mano solo mueve la página dentro de lo que la petición ya puede
ver: cada petición comprueba sus permisos. El cifrado no evita nada y cuesta una credencial en cada
despliegue, que cambiada invalida las listas abiertas.

## Decisión

1. El token es el JSON de la posición y los filtros, en base64url sin relleno.
2. `decode_token` responde el mismo 422 a un token ilegible o con otros filtros.
3. `Settings` no lleva `page_token_key`.

## Consecuencias

- Canone se aparta de AIP-158, *Opacity*, en que el cliente pueda leer el token; lo demás de la
  AIP sigue.
- Cada repositorio con `server/` copia `schemas/page.py` y quita `page_token_key` de su `Settings`
  y de su CI. Un token emitido con Fernet responde 422 tras desplegar, y el cliente vuelve a la
  primera página.
- Consola deja de pedir la clave a un repositorio que ya no la declara.

## Descartado

- **Derivar la clave de otro secreto.** Quita la credencial, pero sigue cifrando lo que no hace
  falta esconder.
- **Firmar el token con HMAC.** Impide cambiarlo, y cambiarlo no da acceso a nada.
- **Que solo posta se aparte.** El motivo vale para todo repositorio de Canone.
