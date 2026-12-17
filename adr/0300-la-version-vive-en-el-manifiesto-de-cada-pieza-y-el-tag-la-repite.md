# ADR-0300 · La versión vive en el manifiesto de cada pieza, y el tag la repite

- **Estado:** Aceptada el 2026-12-16 por el desarrollador, que pidió una sola fuente de verdad, la
  más coherente con Canone y con la práctica habitual
- **Fecha:** 2026-12-16
- **Alcance:** «Versiones» y «Cumplimiento» de `despliegue.md`, el job `canone` de
  `plantilla/.github/workflows/ci.yml` y `scripts/verificar.py`

## Contexto

`qt.md` dice que la versión de la app vive solo en `pyproject.toml`, y el
[ADR-0170](0170-cada-app-guarda-su-numero-de-build-en-su-manifiesto.md) puso el número de build en el
manifiesto de cada app. `despliegue.md` publica un tag `vMAJOR.MINOR.PATCH`. Nada decía quién sube
la versión del manifiesto ni que coincida con el tag.

Comprobado el 2026-12-16 con `verificar.py --todos`: en todos los repositorios con tags, el tag
avanzó y los manifiestos quedaron en su valor inicial. percorso publicó `v0.1.5` con un escritorio
que dice `0.1.0`; equipaggio va por `v0.1.15` con sus piezas en `0.1.0` y `0.0.1`.

`uv version <versión> --no-sync` cambia la versión en `pyproject.toml` y en `uv.lock`, y nada más
([comprobaciones/python.md](../comprobaciones/python.md)).

## Decisión

1. **La versión del repositorio vive en el manifiesto de cada pieza, y todas declaran la misma.**
   Los paquetes de `packages/` quedan fuera: uno canónico se copia sin editar.
2. **El tag es esa versión.** El job `canone` de `ci.yml` pasa a `verificar.py` el tag que construye
   `release.yml`, y falla si no es la versión de las piezas.
3. **Quien crea el tag sube antes la versión de todas las piezas y el número de build de cada app,
   en un commit que el tag señala.**

## Consecuencias

- La versión que muestra una app, y la que manda en su `User-Agent`, es la del release que la trae.
- Cada versión deja un commit con el cambio de versión antes de su tag.
- Un repositorio cuyas piezas declaran versiones distintas falla `verificar.py` hasta que las iguala.

## Descartado

- **El tag como única fuente, escrito en los manifiestos al compilar:** contradice a `qt.md` y al
  ADR-0170, que ya descartó que el CI le pase el número de build a cada herramienta, y deja en git
  una versión que no es la de nada.
- **La versión calculada desde git por el empaquetador, como `hatch-vcs`:** `uv_build` no la admite,
  y JavaScript y Flutter no tienen algo así.
- **Un archivo `VERSION` en la raíz:** sigue haciendo falta que coincida con el tag, y cada
  herramienta lee la versión de su propio manifiesto.
