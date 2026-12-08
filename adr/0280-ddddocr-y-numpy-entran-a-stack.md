# ADR-0280 · ddddocr y NumPy entran a `stack.md`

- **Estado:** Aceptada el 2026-12-08 por el desarrollador.
- **Fecha:** 2026-12-08
- **Alcance:** `stack.md`

## Contexto

`packages/chain/` de percorso lee el texto de un captcha con ddddocr y prepara la imagen con NumPy,
que importa directo. Ninguno de los dos estaba en `stack.md`, y su versión la elegía el repositorio.

## Decisión

1. ddddocr entra en el bloque de Python, para la pieza que lee captchas por OCR, en su última
   versión estable, la 1.6.1.
2. NumPy entra con ddddocr, en su última versión estable, la 2.5.5.

## Consecuencias

- La pieza que los usa los declara con `==`, y `verificar.py` lo comprueba.
- Ninguna página escribe cómo se usan: su fila no tiene «Para».
