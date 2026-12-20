# ADR-0309 · Una fila de `stack.md` empieza con el nombre del software

- **Estado:** Aceptada. El usuario lo pidió (2026-12-19)
- **Fecha:** 2026-12-19
- **Alcance:** [`stack.md`](../stack.md), [`comprobaciones/README.md`](../comprobaciones/README.md) y [`scripts/verificar.py`](../scripts/verificar.py)

## Contexto

La columna «Versiones» de `comprobaciones/` nombra cada software como su fila de `stack.md`, y `verificar.py` lista la fila comprobada con otra versión comparando ese nombre con la primera celda de `stack.md`, sin lo que sigue a la coma. La primera celda no tenía una forma fija: «SQLAlchemy, con el extra `asyncio`» da el nombre, pero «PySide6 y Qt» junta dos, «El plugin `com.autonomousapps.dependency-analysis`» y «El BOM de Compose» son descripciones, y las tres filas de «La API de Android, en …» repetían el nombre antes de la coma. Una comprobación con PySide6 6.11 no salía en la lista: el resto de Canone escribe «PySide6».

## Decisión

1. **La primera celda de una fila de `stack.md` empieza con el nombre del software, sin artículo y como se escribe en el resto de Canone**, y lo que sigue a la coma lo precisa: «dependency-analysis, el plugin `com.autonomousapps.dependency-analysis`», «BOM de Compose».
2. **Si un bloque lleva el mismo software en dos filas, con versiones distintas, la precisión de cada una va sin coma:** «API de Android en `compileSdk`», «`actions/runner` en Windows».
3. **PySide6 es una fila**, con el Qt que trae en la versión.
4. **`verificar.py` toma como nombre lo que va antes de la coma**, sin casos aparte, y falla con una celda que empieza con un artículo.
5. **Una fila de `comprobaciones/` nombra el software así.**

## Consecuencias

- Una acción de CI se distingue de un contenedor porque se nombra `dueño/nombre`.

## Descartado

- **Que `verificar.py` tome los dos nombres de «PySide6 y Qt» y el que sigue a la coma en «MapLibre GL JS, `maplibre-gl`»:** parcha un caso, y deja la primera celda sin forma.
