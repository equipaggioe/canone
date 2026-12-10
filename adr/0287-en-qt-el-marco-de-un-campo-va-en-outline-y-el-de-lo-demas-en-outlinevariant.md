# ADR-0287 · En Qt, el marco de un campo va en `outline` y el de lo demás en `outlineVariant`

- **Estado:** Aceptada el 2026-12-09 por el desarrollador
- **Fecha:** 2026-12-09
- **Alcance:** «Tema» y «Accesibilidad» de `qt.md`, y la plantilla de `qt/`

## Contexto

`Style` dibujaba en `outline` el marco de los campos y también el de todos los paneles. WCAG 2.2
§1.4.11 pide 3:1 solo en lo que identifica un componente, y un panel que solo agrupa no se usa.
Con esa regla, los paneles de una app quedaban con un borde marcado sin que nada lo pidiera.

El campo sí necesita el borde: en percorso, el borde de un campo contrasta 1,27 con su relleno, y
su relleno 1,08 con el panel, así que nada muestra dónde se escribe. Ninguna prueba lo detectaba.
`tokens.py --check` mide `outline`, pero no si `Style` lo usa.

## Decisión

1. El marco de un campo, que es lo que se escribe o se elige, va en `outline`. Un campo es un
   `QLineEdit`, un spin box, un combo box, un `QTextEdit` o un `QPlainTextEdit`.
2. Van en `outlineVariant` el marco que solo agrupa, el de una lista, el de un texto de solo
   lectura y la grilla de las tablas.
3. `test_fields_outlined`, de `tests/test_accessibility.py`, mide el borde de cada campo a
   media altura. Pasa si un píxel del borde contrasta 3:1 con el interior del campo y con lo que
   lo rodea, o si el interior contrasta 3:1 con lo que lo rodea.

## Consecuencias

- Es el reparto de Material 3, el mismo que ya siguen las apps de Flutter: `outline` en el borde
  de un campo de texto, y `outlineVariant` en el de una tarjeta y en un divisor.
- percorso no pasa la prueba hasta que dibuje el borde de sus campos en `outline`. Con ese
  cambio pasa: está comprobado. consola pasa sin cambios.
- La prueba mide lo dibujado, no el rol de la paleta: una app que dibuja sus propios campos
  también queda medida.

## Descartado

- Mantener los paneles en `outline`: pide 3:1 donde WCAG no lo pide.
- Que el campo se distinga solo por su etiqueta: quien ve poco no encuentra dónde escribir.
