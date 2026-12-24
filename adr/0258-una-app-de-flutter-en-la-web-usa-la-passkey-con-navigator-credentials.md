# ADR-0258 · Una app de Flutter en la web usa la passkey con `navigator.credentials`

- **Estado:** Descartada el 2026-12-23 por el usuario: ningún producto usa la passkey en una PWA.
  banditore entra con el código por SMS y posta no usa passkeys. En la web, una app de Flutter
  entra con el flujo de la misma pestaña de «Código de autorización» de `flutter.md`. La propuso
  banditore el 2026-11-30
- **Fecha:** 2026-11-30
- **Alcance:** `autenticacion.md`, `flutter.md` y `repositorio.md`

## Contexto

En la web, [autenticacion.md](../plataformas/autenticacion.md#código-de-autorización) y
[flutter.md](../plataformas/flutter.md#código-de-autorización) hacen entrar a una app de Flutter
con el flujo del servidor en la misma pestaña: abre `GET /api/auth/web/start`, la página de
autorización pide la passkey y el retorno deja la cookie. Ese flujo solo entra.

Lo demás que hace una app con la passkey no tiene camino en la web: crear la passkey al registrarse
(`POST /api/auth/register/cookie` trae la respuesta de `create()`), volver a autenticarse
(`POST /api/auth/reauth/passkey`), vincular otra (`PUT /api/account/passkeys/{id}`) y recuperar la
cuenta (`POST /api/auth/recovery/passkey`). El plugin `passkey` de la plantilla no tiene
implementación web.

La PWA corre en un origin de la lista de las passkeys
([ADR-0257](0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propia-ruta.md)), y la web
de SvelteKit ya llama a WebAuthn desde su propia página.

## Decisión

Todos los puntos son *(propuesta)*.

1. En la web, una app de Flutter usa la passkey con `navigator.credentials.create()` y `.get()`, de
   package:web, en su propio origin: para entrar, registrarse, volver a autenticarse, vincular otra
   y recuperar la cuenta.
2. Entra por `POST /api/auth/passkey/cookie`, como la web, y no por el flujo de la misma pestaña,
   que queda para Flet en la web.
3. El servicio de passkeys de la app tiene una implementación para la web, sobre package:web, y la
   del plugin para las demás plataformas, y la app elige una con un import condicional.
4. La regla de `permissions` de «Passkeys» cuenta también una app de Flutter publicada en la web:
   sin `publickey-credentials-create` y `publickey-credentials-get`, la `Permissions-Policy` de su
   host las niega.

## Consecuencias

- En la web, una app de Flutter ofrece con la passkey lo mismo que en el teléfono.
- La fila «Una app de Flutter o de Flet, en la web» de la tabla de métodos de «Cuentas» se separa:
  Flutter usa la passkey en su página, y Flet, en la misma pestaña.
- Cambian «Código de autorización» y «Passkeys» de `autenticacion.md` y de `flutter.md`.

## Descartado

- **El flujo de la misma pestaña para todo.** La página de autorización solo entra: registrarse,
  volver a autenticarse, vincular y recuperar pedirían una página del servidor para cada uno.
- **Una implementación web en el plugin `passkey`.** El plugin envuelve la API de cada sistema, y
  en el navegador la API es la de la propia página: no hay nada que envolver.
