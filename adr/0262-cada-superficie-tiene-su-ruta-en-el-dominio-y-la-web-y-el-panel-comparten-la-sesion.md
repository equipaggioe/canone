# ADR-0262 · Cada superficie tiene su ruta en el dominio, y la web y el panel comparten la sesión

- **Estado:** Aceptada el 2026-12-01 por el desarrollador: las superficies van en rutas del dominio,
  la web y el panel comparten la sesión, sin `landing` la raíz lleva a una superficie, y el login
  de la web vuelve a la superficie que lo empezó. Los puntos marcados *(propuesta)* se eligieron al
  construirlo, sin preguntar. Reemplaza el punto 2 del
  [ADR-0071](0071-cada-app-tiene-su-instancia-de-valkey-y-cada-superficie-su-host-en-caddy.md) y
  el punto 2 del [ADR-0221](0221-el-rp-id-y-los-origins-de-las-passkeys-salen-de-settings.md).
- **Fecha:** 2026-12-01
- **Alcance:** «Caddy» de [`plataformas/despliegue.md`](../plataformas/despliegue.md), «Código de
  autorización», «Código por SMS» y «Passkeys» de
  [`plataformas/autenticacion.md`](../plataformas/autenticacion.md), «Push» de
  [`plataformas/transversal.md`](../plataformas/transversal.md), «Entrega» y «Push» de
  [`plataformas/sveltekit.md`](../plataformas/sveltekit.md); `Caddyfile`, los sitios e
  `install.py` de `plantilla/infra/`; `services/clients.py`, `services/authorization.py`,
  `routers/authorization.py`, `services/codes.py`, `services/passkeys.py`, `services/web_push.py`
  y sus pruebas en
  `plantilla/server/`; `scripts/infra/caddy.sh`, `scripts/infra/install.sh` y
  `scripts/verificar.py`

## Contexto

El ADR-0071 le daba a cada superficie su host: `landing` en `<dominio>`, `web` en `app.<dominio>`
y `panel` en `panel.<dominio>`. El desarrollador prefiere las rutas. Ninguna fuente de Canone
obliga a una de las dos formas: ASVS 5.0 §3.5.4, de nivel 2, pide hosts separados para aplicaciones
separadas, pero Canone no lo adopta.

Con rutas, el navegador guarda una sola cookie de sesión para todo el dominio, porque `__Host-`
exige `Path=/`. Separar la sesión del panel pediría otra cookie y que la API supiera de qué
superficie llega cada petición.

Comprobado con SvelteKit 3.4.0 y eslint-plugin-svelte 3.24.1: con `paths.base: '/web'`, el build
queda en la raíz de `build/` y sus enlaces van a `/web/` y a `/web/_app/`. Un enlace sin la base
hace fallar el prerender, y `svelte/no-navigation-without-resolve`, de la configuración
`recommended`, lo marca. `caddy.sh` pasa con el Caddy 2.11.9 de `caddy.pref`.

## Decisión

1. `landing` va en `/`, `web` en `/web/` y `panel` en `/panel/` de `<dominio>`. `/web` y `/panel`
   llevan a su ruta.
2. La web y el panel comparten la sesión: una sola `__Host-session` para el dominio.
3. Sin `landing`, `/` lleva a `/web/`, o a `/panel/` si tampoco hay `web`. *(propuesta)* Una ruta
   que ninguna pieza sirve responde 404.
4. El flujo de la web empieza en `GET /api/auth/web/start?surface=<superficie>`, con `web` o
   `panel`, y al volver va a `/<superficie>/`. *(propuesta)* Sin una de las dos, muestra el error
   en el navegador y no deja la cookie.
5. *(propuesta)* La URI de retorno del cliente `web`, la lista de origins de las passkeys y el
   host de la línea del SMS son los de `<dominio>`.
6. *(propuesta)* `paths.base` es `/web` en `web/` y `/panel` en `panel/`, y `landing/` no lo
   lleva. `verificar.py` lo comprueba.
7. *(propuesta)* El sitio `<app>.caddy` sirve el dominio e importa las piezas de
   `/etc/caddy/sites/<app>/`, que `install.py` vacía y vuelve a escribir en cada corrida.
8. *(propuesta)* El `navigate` de un Web Push va relativo al alcance de la suscripción, como
   `./account`, y el service worker lo resuelve contra el alcance de su registro. El navegador
   que muestra el mensaje sin el service worker lo resuelve igual (Push API, *Receiving a Push
   Message*). El de FCM sigue siendo la ruta de la app, `/account`.

## Consecuencias

- Un navegador tiene una sola cuenta abierta en la web y en el panel. El superadministrador que
  quiere ver la web como la ve un cliente usa otro perfil o una ventana privada, y cerrar sesión en
  una superficie la cierra en las dos.
- La landing comparte origen con la sesión: recibe la cookie, y un script de cualquier superficie
  corre en el mismo origen que la API.
- Cada enlace de la web y del panel pasa por `resolve()`.
- Un despliegue necesita un solo registro DNS.
- `apple-app-site-association` y `assetlinks.json` los sirve la landing en la raíz: un producto
  sin landing no los tiene.
- El service worker de cada pieza abre `navigate` contra su alcance.
- Cada repositorio cambia `paths.base` de `web/` y `panel/`, las URL de sus pruebas en el
  navegador y el enlace que inicia el login con passkey. Los hosts de Consola (`canone.hosts`)
  pasan a ser uno.

## Descartado

- **Los subdominios del ADR-0071:** aíslan la sesión de cada superficie, pero el desarrollador
  prefiere las rutas.
- **Una cookie por superficie, con la API del panel en `/panel/api/*`:** separa las sesiones, y el
  desarrollador eligió una sola.
- **Volver siempre a `/web/` después del login:** el superadministrador que entra desde el panel
  terminaría en la web.
- **`navigate` con la ruta del dominio, como `/account`:** abre la landing, porque el navegador la
  resuelve contra el alcance y la ruta absoluta lo descarta.
- **Que solo el service worker le sume la ruta de la pieza:** Safari muestra el mensaje sin él, y
  abriría la landing.
- **Un `appDir` propio en cada pieza:** Caddy sirve cada build desde su carpeta y le quita el
  prefijo de su ruta, así que su `_app/` no choca con el de otra pieza.
