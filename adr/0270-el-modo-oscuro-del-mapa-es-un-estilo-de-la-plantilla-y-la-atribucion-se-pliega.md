# ADR-0270 · El modo oscuro del mapa es un estilo de la plantilla, y la atribución se pliega

- **Estado:** Aceptada el 2026-12-05 por el desarrollador.
- **Fecha:** 2026-12-05
- **Alcance:** `transversal.md`, «Mapas», la plantilla del servidor y `scripts/verificar.py`

## Contexto

`transversal.md` pedía el estilo `dark` de OpenFreeMap en el modo oscuro y la atribución siempre a la
vista. En el teléfono de banditore (Samsung Galaxy S10e), el mapa oscuro era ilegible:

| Elemento del `dark` | Valor | Contraste con el fondo `rgb(12,12,12)` |
|---|---|---|
| Nombre de las calles | 10, `rgb(80,78,78)` | 2,4:1 (`positron` usa 12 a 13) |
| Calles secundarias | `#181818` | 1,1:1 |
| Avenidas | 7 % de luz | casi negras |

La atribución, con un botón de 48 × 48 por cada fuente, ocupaba una franja del mapa, y los tres
nombres (OpenFreeMap, OpenMapTiles y OpenStreetMap) parecían una leyenda repetida.

Al probar el estilo nuevo, MapLibre Android siguió dibujando el estilo anterior después de que el
servidor cambió el archivo, aunque lo volvió a pedir y la respuesta llevaba `Cache-Control:
no-store`: el cambio se vio solo cuando la URL cambió. Se reprodujo dos veces en el mismo teléfono.

## Decisión

1. El modo oscuro usa `map_dark.json`, un archivo canónico de la plantilla del servidor que
   `scripts/mapa.py` escribe desde la copia del `dark` de OpenFreeMap en `fuentes/`. Cambia:
   - el fondo a azul noche `#18202C`;
   - las calles a `#6B7B96` (3,8:1), las avenidas a un verde azulado apagado `#6F948E` (4,9:1) y
     las autopistas a un dorado apagado `#857B63` (3,9:1), con un borde casi del color del fondo;
   - los edificios a `#212A3A`, apenas sobre el fondo, para que no compitan con las calles;
   - el agua a `#0F3554`, los parques a `#1B3A2A` y las vías del tren a `#6E5F82`;
   - los nombres de las calles a `#E3E8F0` (13,3:1), al tamaño de `positron`, en mayúsculas y
     minúsculas y con un borde del color del fondo; las ciudades en crema y las colonias en azul
     claro, 1,3 veces más grandes;
   - las calles, 1,5 veces más anchas.

   Las teselas, las fuentes y los íconos siguen siendo de OpenFreeMap.
2. El servidor entrega el archivo en `/api/config/map/dark`, y la configuración da su URL completa,
   con `?v=` y los primeros 12 caracteres hexadecimales de su SHA-256. La URL es completa porque
   un cliente instalado la pasa tal cual a MapLibre.
3. La atribución es una línea de enlaces de 10 sp en las apps y de 10 px en la web, en una esquina
   del mapa, a la vista al abrir el mapa. A los 5 s, o al primer toque del mapa, se pliega en un
   botón (i) de 48 × 48 que la vuelve a abrir. La guía de atribución de OSM admite plegarla así
   (*Interactive maps*), y los enlaces dentro de la línea quedan exentos del objetivo de 48 × 48,
   como un enlace dentro de una frase. 10 es lo más chico que sigue siendo legible.
4. `verificar.py --canone` comprueba que la plantilla salga de `fuentes/`, y `--repo`, que la copia
   de un servidor no se haya editado.

## Consecuencias

- Cambiar un color del modo oscuro se hace en `verificar.py` y se escribe con `scripts/mapa.py`.
  Actualizar el `dark` de `fuentes/` regenera el estilo con la versión nueva de los íconos de
  OpenFreeMap.
- Un servidor con mapa copia `map_dark.json` y agrega la ruta que lo entrega.
- La atribución deja de estar siempre a la vista: quien la busca la abre con (i).

## Descartado

- **Usar `positron` también en el oscuro.** Un mapa claro en una app oscura deslumbra de noche,
  que es cuando se usa el modo oscuro.
- **El `fiord` de OpenFreeMap.** Tiene los mismos nombres de 10 que el `dark`.
- **Ajustar el estilo en cada cliente** con `setLayerProperties`. Se repite en cada cliente y
  depende de los ids de las capas de OpenFreeMap en cada uno.
- **Una paleta gris** con solo más contraste. Se probó en el teléfono: legible, pero sin distinguir
  calles, avenidas, agua y parques.
- **Quitar la atribución.** La licencia ODbL de los datos la exige, y OpenMapTiles y OpenFreeMap la
  piden.
- **Confiar en las cabeceras de caché.** MapLibre siguió con el estilo anterior con `no-store`.
