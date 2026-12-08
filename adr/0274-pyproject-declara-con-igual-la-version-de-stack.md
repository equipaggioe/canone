# ADR-0274 · `pyproject.toml` declara con `==` la versión que fija `stack.md`

- **Estado:** Aceptada el 2026-12-08 por el desarrollador, que eligió `==` entre eso y comparar
  `uv.lock` con `stack.md`.
- **Fecha:** 2026-12-08
- **Alcance:** `python.md`, `flet.md`, `scripts/verificar.py` y los `pyproject.toml` de
  `plantilla/`

## Contexto

`python.md` declaraba con `>=` la versión de `stack.md`, y `uv.lock` fijaba la exacta. Con `>=`,
un `uv lock` resuelve la última versión publicada: percorso y presenze quedaron con PySide6 6.12.1
cuando `stack.md` fija la 6.12.0, sin que nadie la adoptara. ADR-0273 dice que una versión nueva
entra solo cuando se adopta, y con `>=` nada lo impedía.

## Decisión

1. `pyproject.toml` declara con `==` cada paquete que fija `stack.md`, y `uv_build` sin tope: con
   `==` el tope no hace falta.
2. `verificar.py` exige el `==`, como ya lo exigía en el `[project]` de Flet.
3. Lo que `stack.md` no fija sigue con `>=`, y `uv.lock` lo fija.

## Consecuencias

- Cada repositorio con Python cambia sus `>=` de `stack.md` a `==` y regenera su `uv.lock`; uno que
  había resuelto una versión más nueva vuelve a la de `stack.md`. Hasta hacerlo, `verificar.py
  --repo` lo reporta.
- Una versión nueva de `stack.md` se adopta cambiando el `==` en cada repositorio, como ya pasaba
  con `package.json`.

## Descartado

- **Dejar `>=` y comparar `uv.lock` con `stack.md`.** Detecta la versión nueva después de que
  entró, en vez de impedirla.
- **`~=`, que deja pasar los parches.** PySide6 6.12.1 es un parche, y rompió deptry y Pyrefly.
