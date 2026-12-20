# ADR-0308 · Se comprueba cuando hace falta, y una fila de otra versión no se descarta

- **Estado:** Aceptada. El usuario lo pidió (2026-12-19)
- **Fecha:** 2026-12-19
- **Alcance:** [`comprobaciones/README.md`](../comprobaciones/README.md) y el tema de `pendientes/` del ADR-0301

## Contexto

Al pasar a `comprobaciones/` lo que guardan los ADR ([ADR-0301](0301-las-comprobaciones-de-los-adr-se-pasan-todas-al-registro.md)) se propusieron dos cosas: no pasar la comprobación de un software cuya versión cambió y cuya convención ya no existe, y escribir la prueba de CI de cada fila pasada que el CI pudiera repetir.

Las dos van contra el fin del registro: guardar lo que ya se probó, para consultarlo antes de probar y no repetirlo. El resultado con una versión anterior sigue diciendo qué pasó con ella, y escribir la prueba de una fila ya registrada es volver a comprobarla sin que nadie lo necesite.

## Decisión

1. **Se comprueba cuando hace falta saber algo, y el registro guarda lo comprobado.** Una fila no pide una prueba nueva: la prueba de CI se escribe al comprobar, no después.
2. **Una fila con una versión distinta de la de `stack.md` no se descarta.** Se vuelve a comprobar cuando hace falta saberlo con la versión nueva.
3. **Una fila no se borra por el tiempo ni por la versión.** Cambia al volver a comprobarla, y se corrige o se borra si se descubre que estaba mal comprobada. Lo que se borra cuando una trampa desaparece es la convención que la fila sostenía.
4. **Las comprobaciones de los ADR se pasan todas, como filas «A mano».**

## Descartado

- **No pasar la comprobación de un software cuya versión cambió en `stack.md`, si su convención ya no existe:** pierde un resultado que evita repetir la prueba, solo para que la fila no aparezca entre las de otra versión.
- **Escribir la prueba de cada fila pasada que el CI pueda repetir:** es volver a comprobar lo que nadie necesita saber.
