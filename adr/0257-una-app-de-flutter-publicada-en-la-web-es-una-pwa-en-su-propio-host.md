# ADR-0257 · Una app de Flutter publicada en la web es una PWA en su propio host

- **Estado:** Propuesta. La propone banditore el 2026-11-30; ningún punto está confirmado
- **Fecha:** 2026-11-30
- **Alcance:** `flutter.md`, `transversal.md`, `despliegue.md`, `autenticacion.md`, `plantilla/infra/`,
  `plantilla/server/`, `plantilla/.github/workflows/release.yml` y `scripts/verificar.py`

## Contexto

[flutter.md](../plataformas/flutter.md#proyecto) deja que una app salga también en la web «si el
repositorio lo elige», pero [despliegue.md](../plataformas/despliegue.md#caddy) sirve solo tres
hosts: `landing` en `<dominio>`, `web` en `app.<dominio>` y `panel` en `panel.<dominio>`. El tema
está abierto en [pendientes/apps-segun-su-publico.md](../pendientes/apps-segun-su-publico.md).

banditore tiene dos apps de Flutter, `mobile-customer/` y `mobile-vendor/`, y las ofrece como PWA
mientras no tenga la cuenta de desarrollador de iOS. Su `app.<dominio>` es de `web/`, un panel de
vendedores en SvelteKit, y el desarrollador confirmó para las PWA los hosts `cliente.<dominio>` y
`vendedor.<dominio>`. posta tiene la misma necesidad con sus dos apps.

Hoy, una PWA en otro host no funciona aunque Caddy la sirva: `surfaces()` de
`services/clients.py`, que `verificar.py` compara, arma con los tres hosts la URI de retorno del
cliente `web` y la lista de origins de las passkeys, y una ceremonia desde otro origin falla.

## Decisión

Todos los puntos son *(propuesta)*.

1. Una app de `mobile/` que el repositorio publica en la web se compila con `flutter build web` y
   se sirve como PWA en un host propio, `<nombre>.<dominio>`, nunca en `app.<dominio>`, que es de
   `web/`.
2. El repositorio declara el nombre del host de cada PWA en `PWAS` de `clients.py`, el archivo que
   completa cada repositorio, con la carpeta de la pieza como clave: banditore,
   `{"mobile-customer": "cliente", "mobile-vendor": "vendedor"}`. `surfaces()` suma esos hosts, y
   con ellos el cliente `web` tiene la URI de retorno de cada PWA y la passkey acepta su origin.
3. Una app de Flutter lleva, además de `ANDROID` e `IOS`, la variable `RELEASE_<PIEZA>_WEB` de
   [transversal.md](../plataformas/transversal.md#distribución).
4. Con `RELEASE_<PIEZA>_WEB` en `true`, `release.yml` compila la PWA del tag y el artefacto la
   lleva en `<pieza>/`, junto a `web/`, `panel/` y `landing/`. `deploy.py` la deja en
   `current/<pieza>/`, como las demás superficies.
5. `install.py --pwa <pieza>=<nombre>` instala el sitio `<app>-<pieza>.caddy`, que sirve
   `current/<pieza>/` en `<nombre>.<dominio>` con el bloque `surface` y
   `X-Robots-Tag: noindex, nofollow`. `/api/*` va al servidor en el mismo origen, como en cada
   superficie ([autenticacion.md](../plataformas/autenticacion.md#sesión)).
6. La PWA usa la estrategia de URL de hash, la que Flutter trae por defecto: Caddy solo sirve `/`,
   que tiene `index.html`, y no hace falta un `200.html`.
7. La PWA no carga nada de otro origen: el build lleva CanvasKit, con `--no-web-resources-cdn`, y
   las bibliotecas de JavaScript de sus plugins, como `maplibre-gl`. Su CSP, en una etiqueta `meta`
   de `web/index.html`, es `default-src 'self'` más lo que pida el motor de Flutter, como
   `'wasm-unsafe-eval'` en `script-src`. *(Sin comprobar contra Flutter 3.50.1.)*
8. La PWA presenta su sesión con la cookie de la web, por `/api/auth/<método>/cookie`, y recibe
   push por la Push API, con un service worker propio en `web/` de la pieza que cumple lo que
   [sveltekit.md](../plataformas/sveltekit.md#push) pide al de la web: mostrar el mensaje
   declarativo en `push`, abrir su `navigate` y volver a suscribirse en `pushsubscriptionchange`.

## Consecuencias

- Un repositorio puede tener `web/` en `app.<dominio>` y sus apps de Flutter como PWA a la vez.
- El nombre de cada host vive en dos lugares, `PWAS` del repositorio y `--pwa` de quien despliega:
  un host que falta en `PWAS` sirve la PWA, pero la passkey falla en ella. `install.py` no lee el
  código del repositorio.
- Cambian `flutter.md` («Proyecto», «Push» y «Entrega»), «Distribución» de `transversal.md`,
  «Caddy» y «Versiones» de `despliegue.md`, la lista de origins de «Passkeys» de
  `autenticacion.md`, `services/clients.py`, `install.py`, `deploy.py`, `release.yml`, los hosts de
  Consola (`canone.hosts`) y las variables que comprueba `verificar.py`.

## Descartado

- **La PWA en `app.<dominio>`.** Es de `web/`, y un repositorio con dos apps no tiene dónde poner
  la segunda.
- **El host sacado de la carpeta, como `customer.<dominio>`.** Evita declararlo, pero el nombre de
  la carpeta está en inglés y el host lo ve el usuario: banditore quiere `cliente.` y `vendedor.`.
- **La estrategia de URL de ruta.** Pide que Caddy responda `index.html` a cada ruta que no existe,
  y el bloque `surface` lo hace solo con un `200.html` que el build de Flutter no trae.
