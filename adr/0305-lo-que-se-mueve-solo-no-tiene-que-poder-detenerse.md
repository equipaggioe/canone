# ADR-0305 · Lo que se mueve solo no tiene que poder detenerse

- **Estado:** Aceptada. El usuario lo pidió el 2026-12-17: la convención es exagerada, y las
  animaciones quedan siempre encendidas
- **Fecha:** 2026-12-17
- **Alcance:** [`transversal.md`](../plataformas/transversal.md#accesibilidad),
  [`qt.md`](../plataformas/qt.md), `plantilla/qt/tests/test_accessibility.py` y
  `plantilla/qt/tests/conftest.py`

## Contexto

«Accesibilidad» de `transversal.md` escribía WCAG 2.2 §2.2.2: lo que se mueve, parpadea o se
desplaza solo más de 5 segundos se puede pausar, detener u ocultar, y lo que se actualiza solo,
también o cambiar de frecuencia. La prueba canónica de Qt lo medía con `test_motion_stops`, y cada
repositorio daba en `screen` un `stop_motion` que lo detenía todo
([ADR-0216](0216-un-cliente-de-qt-mide-su-accesibilidad-con-una-prueba-canonica.md)).

En Consola eso era una casilla «Animaciones» en el menú Ver, para un cursor que parpadea y un LED
que pulsa mientras un endpoint está listo.

## Decisión

1. `transversal.md` no escribe WCAG 2.2 §2.2.2: lo que se mueve o se actualiza solo no tiene que
   poder detenerse.
2. `tests/test_accessibility.py` no mide 2.2.2, y el protocolo `Screen` no tiene `stop_motion`.

## Consecuencias

- Un cliente no necesita una opción para detener sus animaciones.
- Cada repositorio de Qt copia otra vez `tests/test_accessibility.py` y quita `stop_motion` de su
  `tests/conftest.py`: hasta entonces, `verificar.py` falla por la copia.
- Nada mide ya que un cliente no tenga animaciones sin fin que no se detienen.
