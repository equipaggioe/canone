# ADR-0273 · Una versión se mantiene, y se sube solo si lo que trae pesa más que el trabajo

- **Estado:** Aceptada el 2026-12-08 por el desarrollador: el objetivo es mantener una misma
  versión, y actualizar solo cuando la conveniencia de la nueva supere el trabajo.
- **Fecha:** 2026-12-08
- **Alcance:** `stack.md` y la revisión de `stack.md` en `plataformas/README.md`

## Contexto

«Versiones» de `stack.md` decía que lo demás usa la última versión estable, y la revisión pedía una
razón, comprobada con la última versión, para cada una que no subía. En la práctica, eso volvía la
última versión el estado normal y cada versión vieja una excepción que justificar.

Los repositorios con Qt quedaron con dos versiones de PySide6: percorso y presenze con 6.12.1, que
`uv lock` resolvió desde `pyside6>=6.12.0`, y consola y posta con 6.12.0, la de `stack.md`. La
6.12.1 rompe deptry y Pyrefly en la plantilla ([comprobaciones/qt.md](../comprobaciones/qt.md)), y nadie decidió subirla.

## Decisión

1. Una tecnología se queda en la versión que fija `stack.md`. Entra con la última estable, o la
   última LTS.
2. Una versión nueva se propone en una revisión de `stack.md`, con lo que trae y el trabajo de
   adoptarla en cada repositorio que usa la tecnología, y se adopta solo si lo que trae pesa más.
   Lo decide el desarrollador.
3. Una versión más nueva que resuelve un `uv lock` o un `pnpm install` no cuenta como adoptada.

## Consecuencias

- Una revisión de `stack.md` ya no exige una razón para cada versión que no sube: propone las que
  convienen.
- Las razones que las páginas dan para no estar en la última versión siguen valiendo para cuando la
  tecnología entró.
- Nada comprueba todavía que el `uv.lock` de un repositorio tenga la versión de `stack.md`:
  `python.md` deja `>=` en `pyproject.toml`.
