# ADR-0338 · Cada fila de «Cumplimiento» cita sus convenciones

- **Estado:** Aceptada. El 2026-12-26 el desarrollador pidió el estado de cada convención, y no solo el de cada sección. Se eligió al construirlo *(propuesta)*: que la fila cite un fragmento, en lugar de darle un id a cada convención.
- **Fecha:** 2026-12-27
- **Alcance:** «Cumplimiento» de cada página, `plataformas/README.md`, `README.md` y `scripts/verificar.py`

## Contexto

El [ADR-0337](0337-verificar-dice-que-secciones-sigue-cada-repositorio.md) dejó el estado en la sección, y una sección puede tener muchas convenciones y pocas filas: «Accesibilidad» de `transversal.md` tiene 54 y una fila, así que `sigue` decía muy poco. Una fila ya decía qué comprueba, con otras palabras que las de su convención, y un programa no podía unirlas.

## Decisión

1. Cada fila de «Cumplimiento» cita un fragmento de cada convención que comprueba, en la columna «Cita».
2. Una cita está una sola vez en su sección, y `--canone` falla si no está o si está más de una vez.
3. Cada incumplimiento de `verificar.py` cita su convención. Si no la dice, es la de la fila que nombra su archivo, la estructura que lo lleva o la única que `verificar.py` comprueba en la sección.
4. `--json` da las citas de cada detalle. Un detalle sin citas habla de la sección entera.
5. Un archivo que falta y sin el que `verificar.py` no mira una sección, como `ci.yml`, deja sin comprobar lo demás de esa sección.

## Consecuencias

- De las 2.258 convenciones, 676 tienen al menos una herramienta que las mira. Las demás salen sin comprobar.
- Cambiar las primeras palabras de una convención comprobada, o escribir otra que empiece igual, hace fallar `--canone` hasta corregir la cita.
- Una fila puede comprobar solo una parte de la convención que cita: «Convención» dice cuál.
- Las citas agregan 18.000 caracteres a las páginas.

## Descartado

- **Un id en cada convención:** se escribiría en las 2.258, también en las que nadie comprueba, y quien lee la página lo lee cada vez.
- **Un archivo aparte con los enlaces:** al cambiar una convención no se ve que hay que cambiarlo.
- **Citar por el número de línea o de orden:** cambia al agregar una convención antes, y apunta a otra sin avisar.
