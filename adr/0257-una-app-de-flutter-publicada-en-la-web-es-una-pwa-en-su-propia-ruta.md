# ADR-0257 · Una app de Flutter publicada en la web es una PWA en su propia ruta

- **Estado:** Aceptada el 2026-12-01 en su punto 1 por el desarrollador: la PWA de una app de
  Flutter va en su propia ruta de `<dominio>`. Los puntos 2 a 8 siguen en *(propuesta)*. La
  propuso banditore el 2026-11-30, con un host propio, y el 2026-12-01 pasó a una ruta propia,
  por el
  [ADR-0262](0262-cada-superficie-tiene-su-ruta-en-el-dominio-y-la-web-y-el-panel-comparten-la-sesion.md)
- **Fecha:** 2026-11-30
- **Alcance:** `flutter.md`, `transversal.md`, `despliegue.md`, `plantilla/infra/`,
  `plantilla/.github/workflows/release.yml` y `scripts/verificar.py`

## Contexto

[flutter.md](../plataformas/flutter.md#proyecto) deja que una app salga también en la web «si el
repositorio lo elige», pero [despliegue.md](../plataformas/despliegue.md#caddy) sirve solo tres
superficies: `landing` en `/`, `web` en `/web/` y `panel` en `/panel/` de `<dominio>`. El tema
está abierto en [pendientes/apps-segun-su-publico.md](../pendientes/apps-segun-su-publico.md).

banditore tiene dos apps de Flutter, `mobile-customer/` y `mobile-vendor/`, y las ofrece como PWA
mientras no tenga la cuenta de desarrollador de iOS. Su `web/` es un panel de vendedores en
SvelteKit. posta tiene la misma necesidad con sus dos apps.

En una ruta del dominio, la PWA está en el mismo origin que la web: la lista de origins de las
passkeys ya la acepta, y la cookie de la sesión es la misma.

## Decisión

Los puntos 2 a 8 son *(propuesta)*.

1. Una app de `mobile/` que el repositorio publica en la web se compila con `flutter build web` y
   se sirve como PWA en una ruta propia de `<dominio>`, `/<nombre>/`, nunca en `/web/` ni en
   `/panel/`.
2. El repositorio fija la ruta de cada PWA en `release.yml`, con `--base-href /<nombre>/`:
   banditore, `/cliente/` para `mobile-customer` y `/vendedor/` para `mobile-vendor`.
3. Una app de Flutter lleva, además de `ANDROID` e `IOS`, la variable `RELEASE_<PIEZA>_WEB` de
   [transversal.md](../plataformas/transversal.md#distribución).
4. Con `RELEASE_<PIEZA>_WEB` en `true`, `release.yml` compila la PWA del tag y el artefacto la
   lleva en `<pieza>/`, junto a `web/`, `panel/` y `landing/`. `deploy.py` la deja en
   `current/<pieza>/`, como las demás superficies.
5. `install.py --pwa <pieza>=<nombre>` escribe en las piezas del sitio una que sirve
   `current/<pieza>/` en `/<nombre>/` con el bloque `piece` y `X-Robots-Tag: noindex, nofollow`,
   y lleva `/<nombre>` a `/<nombre>/`.
6. La PWA usa la estrategia de URL de hash, la que Flutter trae por defecto: Caddy solo sirve
   `/<nombre>/`, que tiene `index.html`, y no hace falta un `200.html`.
7. La PWA no carga nada de otro origen: el build lleva CanvasKit, con `--no-web-resources-cdn`, y
   las bibliotecas de JavaScript de sus plugins, como `maplibre-gl`. Su CSP, en una etiqueta `meta`
   de `web/index.html`, es `default-src 'self'` más lo que pida el motor de Flutter, como
   `'wasm-unsafe-eval'` en `script-src`. *(Sin comprobar contra Flutter 3.50.1.)*
8. La PWA presenta su sesión con la cookie de la web, por `/api/auth/<método>/cookie`, y recibe
   push por la Push API, con un service worker propio en `web/` de la pieza, con alcance
   `/<nombre>/`, que cumple lo que [sveltekit.md](../plataformas/sveltekit.md#push) pide al de la
   web: mostrar el mensaje declarativo en `push`, abrir su `navigate` y volver a suscribirse en
   `pushsubscriptionchange`.

## Consecuencias

- Un repositorio puede tener `web/` y sus apps de Flutter como PWA a la vez, todas en el mismo
  dominio y con la misma sesión.
- La ruta de cada PWA vive en dos lugares, `release.yml` del repositorio y `--pwa` de quien
  despliega: con una ruta distinta en cada uno, la PWA carga su `index.html` pero no sus archivos.
  `install.py` no lee el código del repositorio.
- Cambian `flutter.md` («Proyecto», «Push» y «Entrega»), «Distribución» de `transversal.md`,
  «Caddy» y «Versiones» de `despliegue.md`, `install.py`, `deploy.py`, `release.yml` y las
  variables que comprueba `verificar.py`.

## Descartado

- **La PWA en `/web/`.** Es de `web/`, y un repositorio con dos apps no tiene dónde poner la
  segunda.
- **La ruta sacada de la carpeta, como `/customer/`.** Evita declararla, pero el nombre de la
  carpeta está en inglés y la ruta la ve el usuario: banditore quiere `/cliente/` y `/vendedor/`.
- **La estrategia de URL de ruta.** Pide que Caddy responda `index.html` a cada ruta que no existe,
  y el bloque `piece` lo hace solo con un `200.html` que el build de Flutter no trae.
