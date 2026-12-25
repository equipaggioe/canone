# ADR-0329 · La web dibuja sobre el mapa con Terra Draw

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, en su punto 1. Los puntos 2 y 3 salen de lo
  comprobado al probarlo
- **Fecha:** 2026-12-24
- **Alcance:** «Mapas» de [`plataformas/sveltekit.md`](../plataformas/sveltekit.md), [`stack.md`](../stack.md),
  `scripts/verificar.py` y [`comprobaciones/sveltekit.md`](../comprobaciones/sveltekit.md)

## Contexto

El panel de cadenza dibuja las geocercas y las filas de un acceso con Leaflet-Geoman, que solo funciona
con Leaflet. `stack.md` tiene MapLibre GL JS para el mapa, y nada para dibujar sobre él.

## Decisión

1. Lo que el usuario dibuja o edita sobre el mapa de una web se hace con Terra Draw, con
   `terra-draw-maplibre-gl-adapter`.
2. El dibujo se detiene antes de cambiar el estilo del mapa y empieza otra vez con el nuevo.
3. Una figura guardada entra redondeada a 9 decimales.

## Consecuencias

- `stack.md` suma dos paquetes, que solo declara la web que dibuja.
- Entra la 1.41.0: la 1.41.1 lleva menos de un día publicada.
- Arrastrar un vértice pide el puntero: la página ofrece además otra forma de cambiar la figura, por la
  regla de [transversal.md](../plataformas/transversal.md#accesibilidad).

## Descartado

- **Leaflet-Geoman:** sostiene Leaflet, un segundo motor de mapas, solo para dibujar.
- **Capas y eventos de MapLibre escritos a mano:** cada web repetiría el trazo, los vértices y la
  validación del cruce de lados.
