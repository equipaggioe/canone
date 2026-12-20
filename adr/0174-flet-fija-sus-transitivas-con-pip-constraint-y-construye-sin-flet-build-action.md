# ADR-0174 · Flet fija sus transitivas con `PIP_CONSTRAINT` y construye sin flet-build-action

- **Estado:** Aceptada. El usuario pidió aplicar lo recomendado y correr las pruebas (2026-11-17). El punto 5 lo reemplaza el [ADR-0180](0180-cada-plataforma-se-escribe-como-si-hubiera-cuenta-y-cada-repositorio-elige-donde-publica.md)
- **Fecha:** 2026-11-17
- **Alcance:** [`plataformas/flet.md`](../plataformas/flet.md), «Proyecto», «Almacenamiento» y
  «Entrega»; [`plataformas/transversal.md`](../plataformas/transversal.md), «Distribución»;
  [`plataformas/qt.md`](../plataformas/qt.md), «Entrega»; `fuentes/flet/` y `plantilla/`

## Contexto

Lo que dejó pendiente el
[ADR-0166](0166-flet-escribe-solo-lo-que-elige.md). Comprobado en la distro WSL `Testing` ([comprobaciones/flet.md](../comprobaciones/flet.md) y
[comprobaciones/python.md](../comprobaciones/python.md)): `flet build` empaqueta las versiones de
`PIP_CONSTRAINT`, `uv export` las escribe sin extras, el AppImage abre con `fuse3`, una app con
componentes pasa `flet test`, y un paquete local para Android va como wheel.

Leído en el `action.yml` de flet-build-action v1: corre `uv run`, sin `--locked`.

## Decisión

1. **`flet build` y `flet test` corren con `PIP_CONSTRAINT`** en el `uv.lock` exportado: pip
   resuelve las transitivas, y sin restricciones toma las últimas del día del build.
2. **Salen la regla del prefijo de las claves y la de `clear()`:** una app construida tiene sus
   propias preferencias. `client-storage.md` queda con dos convenciones y sale de `fuentes/flet/`;
   las dos pasan a propias.
3. **El release construye con `uv run flet build` después de `uv sync --locked`, sin
   flet-build-action:** con un `uv.lock` desfasado, la acción construye igual.
4. **El export lleva `--no-emit-local`, y un paquete local entra por `dev_packages` como wheel.**
5. **Ninguna app se publica en macOS ni en iOS hasta que haya cuenta de Apple Developer**, y eso
   se escribe una vez en `transversal.md`, «Distribución». Sale de `qt.md`.

## Consecuencias

- La clave del modo en `plantilla/flet/theme.py` es `theme`, sin prefijo.
- Una transitiva binaria sin wheel en el índice de Flet para Android en la versión de `uv.lock`
  hace fallar el build de Android.

## Descartado

- **Declarar las transitivas con `==` en `[project]`:** choca con «Toda dependencia declarada se
  usa» de stack.md y con deptry.
- **flet-build-action:** construye sin `--locked`.
