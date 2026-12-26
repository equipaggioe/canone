# ADR-0324 · Cada repositorio elige de dónde salen las teselas: de OpenFreeMap o de su servidor

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, que pidió las dos opciones y que cada
  repositorio decida
- **Fecha:** 2026-12-24
- **Alcance:** [`plataformas/transversal.md`](../plataformas/transversal.md), «Mapas»; «CSP» de
  [`sveltekit.md`](../plataformas/sveltekit.md); y
  [`comprobaciones/transversal.md`](../comprobaciones/transversal.md)

## Contexto

El [ADR-0158](0158-las-teselas-son-vectoriales-de-openfreemap-y-cada-cliente-las-dibuja-con-maplibre.md)
dejó una sola fuente de teselas, OpenFreeMap, y descartó las propias por dos razones: que generar cada
país pide un proceso en el servidor, y que ningún producto necesitaba que un tercero no viera qué se
mira. vettore sí lo necesita, y sirve teselas propias.

Las propias tampoco obligan a generar: OpenFreeMap publica cada semana el planeta en PMTiles, con el
esquema de OpenMapTiles, y go-pmtiles corta de ahí una zona sin bajar el resto. Un recorte de México
tardó 52 s, usó 124 MB de memoria y pesa 841 MB
([comprobaciones/transversal.md](../comprobaciones/transversal.md)).

## Decisión

1. Cada repositorio elige: teselas de OpenFreeMap, de su servidor, o de su servidor en las zonas que
   cubre y de OpenFreeMap en las demás.
2. En las tres, las teselas son vectoriales, con el esquema de OpenMapTiles, y los estilos son los
   mismos.
3. Donde las teselas son propias, el servidor entrega también el estilo, las fuentes y los íconos, y
   ningún registro anota qué tesela pidió cada quien.

Reemplaza el punto 1 del ADR-0158 y su descarte de los PMTiles propios.

## Consecuencias

- Un servidor con teselas propias suma disco, la renovación de los archivos y una petición por tesela.
- Con las dos fuentes, OpenFreeMap ve las zonas que el servidor no cubre.
- Falta decidir cómo consigue los archivos un servidor con teselas propias, si los corta del planeta
  de OpenFreeMap o los genera con Planetiler, y con qué biblioteca los lee
  ([pendientes/25-origen-de-las-teselas-propias.md](../pendientes/25-origen-de-las-teselas-propias.md)).
  Hasta entonces `stack.md` no suma paquetes.

## Descartado

- **Solo OpenFreeMap:** ve la dirección IP de cada usuario y la zona que mira.
- **Solo teselas propias:** un producto que no necesita esa privacidad cargaría con el disco y la
  renovación.
