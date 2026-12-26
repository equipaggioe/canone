# ADR-0257 · Una app de Flutter publicada en la web es una PWA en su propia ruta

- **Estado:** Aceptada. Las rutas del punto 2 las reemplaza el
  [ADR-0323](0323-la-ruta-que-ve-el-usuario-tambien-es-codigo-y-va-en-ingles.md). El punto 1, el 2026-12-01 por el desarrollador: la PWA de una app de
  Flutter va en su propia ruta de `<dominio>`. Los puntos 2 a 4, 7 y 8, el 2026-12-19, cuando el
  usuario confirmó las decisiones del plan de banditore `docs/planes/apps_en_la_web.md`. El punto
  6 cambió ese día: la URL es la ruta, no el hash. El 2026-12-23 el usuario aceptó que la PWA use
  el bloque `piece` con un `200.html` (punto 5) y que su CSP vaya solo en su `index.html` (punto 7).
  La propuso banditore el 2026-11-30, con un host propio, y el 2026-12-01 pasó a una ruta propia,
  por el
  [ADR-0262](0262-cada-superficie-tiene-su-ruta-en-el-dominio-y-la-web-y-el-panel-comparten-la-sesion.md).
  En el punto 5, quién escribe el sitio de la PWA lo reemplaza el
  [ADR-0336](0336-lo-que-declara-una-version-viaja-en-su-release-y-lo-aplica-deploy-py.md)
- **Fecha:** 2026-11-30
- **Alcance:** `flutter.md`, `transversal.md`, `despliegue.md`, `autenticacion.md`,
  `plantilla/infra/`, `plantilla/.github/workflows/release.yml` y `scripts/verificar.py`

## Contexto

[flutter.md](../plataformas/flutter.md#proyecto) deja que una app salga también en la web «si el
repositorio lo elige», pero [despliegue.md](../plataformas/despliegue.md#caddy) servía solo tres
superficies: `landing` en `/`, `web` en `/web/` y `panel` en `/panel/` de `<dominio>`. El tema
estuvo abierto en `pendientes/apps-segun-su-publico.md`, borrado el 2026-12-23.

banditore tiene dos apps de Flutter, `mobile-customer/` y `mobile-vendor/`, y las ofrece como PWA
mientras no tenga la cuenta de desarrollador de iOS. Su `web/` es la web del vendedor en
SvelteKit. posta tiene la misma necesidad con sus dos apps.

En una ruta del dominio, la PWA está en el mismo origin que la web: la lista de origins de las
passkeys ya la acepta, y la cookie de la sesión es la misma.

## Decisión

1. Una app de `mobile/` que el repositorio publica en la web se compila con `flutter build web` y
   se sirve como PWA en una ruta propia de `<dominio>`, `/<nombre>/`, nunca en `/web/` ni en
   `/panel/`.
2. El repositorio fija la ruta de cada PWA en `release.yml`, con `--base-href /<nombre>/`:
   banditore, `/cliente/` para `mobile-customer` y `/vendedor/` para `mobile-vendor`.
3. Una app de Flutter con `web/` lleva, además de `ANDROID` e `IOS`, la variable
   `RELEASE_<PIEZA>_WEB` de [transversal.md](../plataformas/transversal.md#distribución).
4. Con `RELEASE_<PIEZA>_WEB` en `true`, `release.yml` compila la PWA del tag y el artefacto la
   lleva en `<pieza>/`, junto a `web/`, `panel/` y `landing/`. `deploy.py` no cambia: deja el
   artefacto entero en `current/`, y con él `current/<pieza>/`.
5. `install.py --pwa <pieza>=<nombre>` escribe en las piezas del sitio una que sirve
   `current/<pieza>/` en `/<nombre>/` con el bloque `piece`, `Cache-Control: no-cache`,
   `X-Robots-Tag: noindex, nofollow` y fuera del registro de la landing, y lleva `/<nombre>` a
   `/<nombre>/`. `release.yml` copia el `index.html` del build a `200.html`, que el bloque
   `piece` responde a una ruta que no es un archivo.
6. La URL de la PWA es la ruta, como en la web y el panel: la app llama a
   `usePathUrlStrategy()`. Una recarga o un aviso tocado abre la app en su ruta.
7. La PWA no carga nada de otro origen salvo el estilo y las teselas del mapa: el build lleva
   CanvasKit, con `--no-web-resources-cdn`, y `scripts/pwa.py` le copia las fuentes de respaldo,
   el lector de mobile_scanner y la copia de maplibre-gl que fija maplibre_gl_web. Su CSP va en
   una etiqueta `meta` de `web/index.html`, con `default-src 'self'`, y la ruta de la PWA no
   lleva otra CSP que el `frame-ancestors 'none'` de todo el sitio.
8. La PWA presenta su sesión con la cookie de la web, por `/api/auth/<método>/cookie`, sin tokens
   en el navegador, y recibe push por la Push API, con `web/sw.js`, el service worker de la
   plantilla, con alcance `/<nombre>/`, que cumple lo que
   [sveltekit.md](../plataformas/sveltekit.md#push) pide al de la web. La suscripción es una por
   sesión y por app ([ADR-0322](0322-la-suscripcion-web-es-una-por-sesion-y-por-app.md)).

## Consecuencias

- Un repositorio puede tener `web/` y sus apps de Flutter como PWA a la vez, todas en el mismo
  dominio y con la misma sesión: salir en una sale en todas.
- La ruta de cada PWA vive en dos lugares, `release.yml` del repositorio y `--pwa` de quien
  despliega: con una ruta distinta en cada uno, la PWA carga su `index.html` pero no sus archivos.
  `install.py` corre antes que `deploy.py` y no lee el código del repositorio. Consola saca
  `--pwa` de `release.yml`.
- La ruta del manifiesto de la PWA (`id`, `start_url` y `scope`) repite la de `release.yml`, y
  `verificar.py` las compara.
- La PWA y las demás superficies se sirven con el mismo bloque `piece` de Caddy.
- Cambian «Web» y «Entrega» de `flutter.md`, «Distribución» y «Push» de `transversal.md`, «Caddy»,
  «Estadísticas» y «Versiones» de `despliegue.md`, «Sesión» de `autenticacion.md`, `install.py`,
  `release.yml`, `scripts/pwa.py`, `scripts/infra/caddy.sh` y `verificar.py`.

## Descartado

- **La PWA en `/web/`.** Es de `web/`, y un repositorio con dos apps no tiene dónde poner la
  segunda.
- **La ruta sacada de la carpeta, como `/customer/`.** Evita declararla, pero el nombre de la
  carpeta está en inglés y la ruta la ve el usuario: banditore ofrece su PWA de cliente también
  en la computadora, y quiere `/cliente/` y `/vendedor/`.
- **Un subdominio por PWA.** Es otro origin: otra cookie, otra sesión, CORS para `/api` y otro
  origin en la lista de las passkeys.
- **La estrategia de URL de hash**, la de Flutter por defecto: la URL no es la de la web y un
  aviso necesita traducir su ruta.
- **Una pieza de Caddy propia de la PWA**, con `try_files {path} /index.html`. Hace lo mismo que
  el bloque `piece` con un `200.html`, y deja dos caminos en Caddy.
- **La CSP de la PWA en una cabecera de Caddy**, igual para toda PWA. Lo que carga cada app de
  otro origen, como el mapa, depende de ella, y una cabecera se suma a la `meta` sin dejar
  abrirla.
