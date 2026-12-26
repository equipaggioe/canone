# Un booleano se pide con una sola casilla

Tema pendiente: **decidido en consola, sin llevar a Canone**.

## Estado (verificado 2026-12-01)

El desarrollador decidió el 2026-12-01, en consola, que un parámetro de sí o no se pide con una sola casilla cuyo texto lo dice todo, y nunca con dos opciones excluyentes: elegir entre dos para decir sí o no obliga a leer las dos para saber qué se elige. Consola lo registra en su ADR-0099 y en `docs/arquitectura/10_catalogo_de_capacidades.md`, y `tests/test_boxes.py` falla si un eje de su catálogo vuelve a pedir un booleano con dos valores. Once parámetros pasaron de dos opciones a una casilla.

Ninguna página de Canone lo dice: ni [qt.md](../plataformas/qt.md), ni [sveltekit.md](../plataformas/sveltekit.md), ni [flutter.md](../plataformas/flutter.md). No urge: se lleva cuando se retome.

## Qué hay que hacer

1. Elegir dónde vive la regla: en una página que comparten las interfaces, o en cada una de las tres.
2. Escribir el ADR de Canone que la registra, con la decisión del desarrollador del 2026-12-01.
3. Revisar los formularios de los repositorios que usan esas páginas, y decidir si `verificar.py` puede comprobar algo.
