# ADR-0340 · Un navegador pregunta por cada archivo de la web, salvo los que llevan un hash en su nombre

- **Estado:** Aceptada el 2026-12-27 por el desarrollador, que pidió corregir que la web se quede en la
  versión anterior sin obligar a nadie a actualizar. Se eligió al construirlo *(propuesta)*: guardar un año
  los archivos de `_app/immutable/`, e incluir `/downloads/*`
- **Fecha:** 2026-12-27
- **Alcance:** «Caddy» de [`plataformas/despliegue.md`](../plataformas/despliegue.md), el `Caddyfile` y
  `deploy.py`

## Contexto

Solo las PWA de Flutter llevaban `Cache-Control: no-cache`. `/`, `/web/` y `/panel/` respondían con
`Last-Modified` y sin `Cache-Control`, y un navegador decide entonces solo cuánto tiempo usa su copia sin
preguntar. En banditore, el 2026-12-27, con la versión 0.0.17 ya en el servidor, Chrome abrió dos veces
`/web/` con la página de la 0.0.15, y solo recargar trajo la nueva.

## Decisión

1. Cada archivo de una pieza y de `/downloads/*` lleva `Cache-Control: no-cache`: el navegador guarda su
   copia, y pregunta al servidor antes de usarla.
2. Un archivo de `_app/immutable/`, que lleva un hash en su nombre, lleva
   `public, max-age=31536000, immutable`. Uno que no existe no lo lleva: recibe la página de la pieza, que
   quedaría guardada con el nombre del archivo.

## Consecuencias

- Abrir la web trae la versión activa. Una página ya abierta no se recarga sola: sigue lo que dice
  [flutter.md](../plataformas/flutter.md#web) para una PWA y
  [sveltekit.md](../plataformas/sveltekit.md) para la web.
- Cada apertura hace una petición por archivo sin hash, que responde 304 si no cambió.

## Descartado

- **`no-store`:** baja todo otra vez en cada apertura.
- **Un tiempo corto, como cinco minutos:** la versión anterior seguiría durante ese rato.
