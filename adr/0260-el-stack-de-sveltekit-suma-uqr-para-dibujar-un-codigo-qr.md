# ADR-0260 · El stack de SvelteKit suma `uqr` para dibujar un código QR

- **Estado:** Propuesta. La propone banditore el 2026-11-30; ningún punto está confirmado
- **Fecha:** 2026-11-30
- **Alcance:** `stack.md` y `sveltekit.md`

## Contexto

La landing de banditore dibuja el código QR de su página de descarga al compilar, con `encode` de
`uqr` 0.1.3 (`src/lib/server/qr.ts`), para que una computadora pase la descarga al teléfono. El
bloque de SvelteKit de [stack.md](../stack.md#sveltekit) no tiene un paquete para dibujar un QR.

## Decisión

Todos los puntos son *(propuesta)*.

1. El bloque de SvelteKit de `stack.md` suma `uqr` 0.1.3, para dibujar un código QR.
2. `sveltekit.md` escribe que el QR se dibuja al compilar, como un `path` de SVG en el marcado de
   la página, sin script ni HTML insertado.

## Consecuencias

- La CSP de la página no cambia: el QR es marcado de la página.

## Descartado

- **`qrcode`, que la landing usaba antes:** entrega el SVG como texto, que la página tiene que
  insertar como HTML; `uqr` entrega la matriz de módulos, y la página dibuja el SVG con su propio
  marcado.
