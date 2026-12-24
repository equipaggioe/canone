# ADR-0322 · La suscripción web es una por sesión y por app, y la PWA guarda solo su página sin conexión

- **Estado:** Aceptada en sus puntos 1 a 3, el 2026-12-19, cuando el usuario confirmó las
  decisiones 4 y 10 del plan de banditore `docs/planes/apps_en_la_web.md`, y en los puntos 4 a 6,
  el 2026-12-23. El punto 4 proponía los hashes de los estilos, y quedó con `'unsafe-inline'`. El
  mismo día el usuario acotó el punto 1: un aviso puede nombrar sus piezas. Lo escribió banditore
  el 2026-12-19 como ADR-0310, en una rama de Canone que no llegó a `main`.
- **Fecha:** 2026-12-19
- **Alcance:** `transversal.md` («Push»), `sveltekit.md` («Push»), `flutter.md` («Web»),
  `plantilla/server/`, `plantilla/flutter/web/`, `plantilla/scripts/pwa.py` y
  `scripts/verificar.py`

## Contexto

Con el [ADR-0257](0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propia-ruta.md), la
web y cada PWA de Flutter están en el mismo dominio y presentan la misma cookie, `__Host-session`
con `Path=/`: en un navegador, son una sola sesión. La suscripción web era una por sesión, y la de
una PWA reemplazaba la de la otra en el mismo navegador: banditore tiene dos PWA, `/cliente/` y
`/vendedor/`, y una persona puede usar las dos.

La web de SvelteKit no guarda nada en la Cache API, y la PWA de Flutter tampoco guardaba la app.
Sin red, abrir la PWA instalada mostraba el error del navegador.

La prueba del 2026-12-19 ([comprobaciones/flutter.md](../comprobaciones/flutter.md)) encontró que
el motor inserta estilos que `default-src 'self'` rechaza, y que skwasm corre sin
`Cross-Origin-Embedder-Policy` con un solo hilo. La del 2026-12-23 encontró que el texto de
esos estilos cambia con el motor y con el navegador: los dos hashes de skwasm en Chromium no
cubren CanvasKit ni Firefox, que corre CanvasKit también con un build `--wasm`.

## Decisión

1. La suscripción web lleva `app`, la pieza que se suscribe: `web`, o la carpeta de una PWA de
   `PWAS`, de `push.py`. Su clave es la sesión y la app, y el servidor responde 422 a otra `app`.
   Un push va a cada suscripción de las sesiones vigentes de la cuenta, como en Android va a cada
   app instalada, salvo que el aviso nombre sus piezas: entonces va solo a ellas. La pieza de una
   app instalada es la del `User-Agent` que abrió su sesión.
2. Registrar una suscripción reemplaza la de la misma app en la sesión, y el mismo endpoint en
   otra sesión o en otra app pasa a la que lo registra: es el mismo navegador.
3. El service worker de la PWA, `web/sw.js` de la plantilla, guarda una sola página,
   `offline.html`, en una caché con la versión en el nombre, y la responde a una navegación que la
   red pierde. No guarda la app: cada apertura la pide al servidor, con `no-cache`. Nada más pasa
   por la caché, tampoco `/api/*`.
4. `style-src` de la CSP de la PWA es `'self' 'unsafe-inline'`: el motor inserta sus estilos con un
   texto que cambia con el motor y con el navegador. `script-src` sigue sin `'unsafe-inline'`, y un
   estilo inyectado solo pide recursos a los orígenes de la CSP.
5. La PWA se compila sin `--wasm`, con CanvasKit, hasta que una medición en un teléfono de gama
   media muestre que skwasm mejora. Queda por medir también skwasm con
   `Cross-Origin-Embedder-Policy: credentialless` solo en la ruta de la PWA, que le da varios
   hilos.
6. Lo que la PWA cargaría de una CDN lo copia al build `scripts/pwa.py`, de `plantilla/scripts/`,
   que `release.yml` corre después de `flutter build web`: las fuentes de respaldo, el lector de
   mobile_scanner y la copia de maplibre-gl que fija maplibre_gl_web. `web/` de cada app copia
   sin editar `sw.js` y `flutter_bootstrap.js`.

## Consecuencias

- Cambian el modelo y la migración de `push_subscription`, `schemas/web_push.py`,
  `services/web_push.py`, `push.py` y sus pruebas, y `openapi.json`. Un repositorio que ya tiene
  la tabla escribe su propia migración: la de la plantilla no se copia.
- La web de SvelteKit manda `app: "web"` con su suscripción.
- Una app no versiona la copia de maplibre-gl: sale del paquete de npm de la versión que fija el
  plugin, revisado contra su integridad.
- `verificar.py` comprueba `style-src` en la CSP de cada PWA.
- `push.later` recibe `pieces`, y una app no manda nada nuevo al registrar su FID.

## Descartado

- **Una suscripción por sesión, la de la última app que se suscribió.** Las dos PWA de banditore en
  el mismo navegador se quitarían la suscripción una a la otra.
- **Una suscripción por navegador, repartida por `app`.** Cada service worker tiene su alcance y
  su suscripción: la Push API no la comparte.
- **Una sesión por PWA.** La cookie es del dominio con `Path=/`, y separarla pide otra cookie y
  otro camino de entrada en el servidor.
- **El service worker que guarda la app.** Una versión vieja quedaría en la caché, y la app ya se
  recarga al ver otra versión en `version.json`.
- **`scripts/fonts.py`, que baja las 727 fuentes que lista el motor.** `scripts/pwa.py` baja solo
  las familias que la app dibuja, y además el lector y el mapa.
- **Los hashes de los estilos del motor en `style-src`.** Un navegador sin medir pierde los estilos:
  Firefox corre CanvasKit con cualquiera de los dos builds, y sus hashes son otros que en Chromium.
  Habría que medirlos otra vez con cada versión de Flutter.
- **Un `nonce` fijo, con la opción `nonce` del motor.** Funciona en Chromium y en Firefox, pero el
  valor va en una página estática que cualquiera lee: no frena una inyección dirigida.
