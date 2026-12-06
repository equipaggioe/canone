# ADR-0269 · El material que el repositorio consulta y no escribe va en `docs/referencia/`

- **Estado:** Aceptada el 2026-12-05 por el desarrollador, salvo el nombre `referencia/` y los
  mockups del punto 1, que son *(propuesta)*.
- **Fecha:** 2026-12-05
- **Alcance:** `documentacion.md`, `repositorio.md` y `scripts/verificar.py`

## Contexto

`docs/` admitía solo `arquitectura/`, `adr/`, `planes/` y su `README.md`. presenze guarda en
`docs/4500/` la guía del SDK de DigitalPersona para el lector U.are.U 4500, con la que se escribió
el driver del desktop, y en `docs/mockups/` los diseños de sus pantallas. `verificar.py` los
reporta como fuera de la convención, y la única salida era borrarlos, aunque se siguen consultando
para cambiar el driver o una pantalla. concordia guarda igual `docs/postman/`.

## Decisión

1. `docs/referencia/` guarda el material que el repositorio consulta para construir y no
   escribe: la documentación de un proveedor y los diseños de pantallas.
2. Lleva una carpeta por tema, nombrada por el proveedor, el producto o el tema, no por un número
   de modelo ni de versión.
3. No rige ni describe el sistema: si una referencia y el código no coinciden, manda el código.
4. Un archivo de `referencia/` no se edita: se agrega una versión nueva o se borra. Lo que el
   repositorio escribe sobre él va en `arquitectura/`, en un ADR o en un plan.
5. `verificar.py` admite `referencia/` en `docs/`.

## Consecuencias

- presenze mueve `docs/4500/` y `docs/mockups/` a `docs/referencia/`.
- Un documento propio no entra por esta carpeta: sigue sin haber bitácoras, notas sueltas ni
  descripciones del sistema fuera de las otras tres.

## Descartado

- **Dejar el material fuera del repositorio.** Se pierde junto al código que lo usó, y quien
  cambie el driver o una pantalla no sabe que existe.
- **Guardarlo dentro de la pieza que lo usa**, como `desktop/sdk/`. Los mockups no son de una
  sola pieza, y un PDF dentro de la pieza entra en su árbol de «Proyecto».
- **Un ADR de cada repositorio que se aparta.** El caso se repite en varios repositorios.
