# De dónde saca sus archivos un servidor con teselas propias

Tema pendiente: [transversal.md](../plataformas/transversal.md#mapas) deja que un repositorio sirva sus propias teselas en PMTiles, y no dice cómo consigue los archivos ni con qué los lee.

## Estado (verificado 2026-12-24)

El desarrollador lo dejó para después. El único repositorio con teselas propias es vettore, que hoy las genera en el servidor con Planetiler y las lee con el paquete `pmtiles` de Python, que [stack.md](../stack.md) no tiene.

| Opción | Lo que se sabe |
| :--- | :--- |
| **A. Recortar cada país del planeta en PMTiles que OpenFreeMap publica cada semana**, con go-pmtiles *(recomendada)* | **Comprobado** ([comprobaciones/transversal.md](../comprobaciones/transversal.md)): México tardó 52 s, usó 124 MB de memoria y pesa 841 MB; los Estados Unidos continentales dan 12 GB. Depende de que OpenFreeMap siga publicando el archivo: si deja de hacerlo, se sigue sirviendo el último recorte |
| **B. Generar cada país en el servidor con Planetiler** | **Leído, sin comprobar:** pide un Java más nuevo que el de Debian 13, que es el de [stack.md](../stack.md#java), o su ejecutable, que trae el suyo, y memoria de al menos la mitad del extracto de OpenStreetMap |

## Qué hay que decidir

- De dónde salen los archivos: A o B.
- Con qué se leen, y las filas de `stack.md`: `pmtiles` y, con A, go-pmtiles.
- Cómo llega go-pmtiles o Planetiler a la máquina, que hoy `packages.py` no instala.
- Cada cuánto se renuevan.
