# ADR-0272 · Un separador de Qt es el hueco entre los paneles, con línea o sin ella

- **Estado:** Aceptada el 2026-12-08 por el desarrollador, que pidió corregir la convención.
- **Fecha:** 2026-12-08
- **Alcance:** `plataformas/qt.md` y `plantilla/qt/tests/test_accessibility.py`

## Contexto

`qt.md` pedía que un separador de `QSplitter` fuera una línea de 1 px, sin abrir un hueco entre
los paneles, y `test_glyphs_contrast` medía su franja como si fuera un glifo: el contraste entre su
fondo y su píxel más distinto, al menos 3:1.

El escritorio de percorso (su ADR-0027) dibuja las columnas como tarjetas con un hueco entre ellas,
y no pinta la línea: el hueco ya muestra dónde termina un panel y empieza el otro. La franja es
transparente salvo el foco, así que la prueba medía 1.00 y fallaba, aunque el separador se ve y se
agarra igual. Los 5 px de la franja son de ADR-0230, que esta decisión no cambia.

## Decisión

1. Un separador de `QSplitter` es el hueco entre dos paneles, con una línea de 1 px o sin ella. La
   franja que lo agarra sigue igual: 5 px, transparente, con el arrastre, Tab, las flechas y el
   foco.
2. La franja no es un glifo: `test_glyphs_contrast` la salta, con el mismo `grabs()` con el que
   `test_targets_measure_24` le pide 5 px en vez de 24.

## Consecuencias

- Los repositorios con Qt copian la versión nueva de `test_accessibility.py`. Hasta copiarla,
  `verificar.py --repo` reporta su copia como separada del canónico.
- Un separador con línea, como el de consola, sigue cumpliendo.

## Descartado

- **Pintar la línea en percorso.** Agrega un trazo que el diseño no necesita, solo para que una
  prueba mida algo.
- **Que la franja dibuje siempre una marca tenue.** Sería un glifo inventado para la prueba, que
  canone no define.
