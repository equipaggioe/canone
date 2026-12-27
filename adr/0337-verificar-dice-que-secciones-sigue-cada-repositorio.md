# ADR-0337 · `verificar.py` dice qué secciones sigue cada repositorio

- **Estado:** Aceptada. El punto 2 lo reemplaza el [ADR-0338](0338-cada-fila-de-cumplimiento-cita-sus-convenciones.md). El 2026-12-26 el desarrollador aceptó los tres cambios: `--json`, que cada fila de «Cumplimiento» diga su sección y que «Se aparta de» admita una sección. Se eligió al construirlo *(propuesta)*: que la fila nombre la sección por su título y no con un enlace, y que lo que tiene el repositorio cuente sin correrlo.
- **Fecha:** 2026-12-26
- **Alcance:** «Cumplimiento» de cada página, `documentacion.md`, `README.md` y `scripts/verificar.py`

## Contexto

El desarrollador quiere ver en Consola qué repositorios siguen cada convención. `verificar.py` solo decía qué falla, y nombraba el documento: que no hubiera un incumplimiento no distinguía lo que se sigue de lo que nadie mira. De las 568 filas de «Cumplimiento», ninguna decía de qué sección era. Un repositorio que se aparta de algo que `verificar.py` no comprueba lo contaba en el texto del ADR, donde un programa no lo encuentra.

## Decisión

1. `verificar.py --json` da el estado de cada sección de cada página en el repositorio: `sigue`, `falta`, `aparta`, `sin_comprobar` o `no_aplica`, con lo que lo dice.
2. El detalle llega a la sección, y no a cada convención: una fila de «Cumplimiento» puede cubrir varias.
3. Cada fila de «Cumplimiento» nombra su sección, y cada incumplimiento de `verificar.py` también. `--canone` falla con una sección que no existe.
4. Una prueba canónica sin editar, una regla de ruff activa o un comando de `ci.yml` cuentan como comprobados sin correrlos: los corre el CI del repositorio.
5. «Se aparta de» nombra una página y una sección cuando `verificar.py` no comprueba la convención.

## Consecuencias

- `sigue` quiere decir que pasa lo comprobado, no que toda la sección se cumpla: el detalle dice qué quedó sin comprobar.
- Un repositorio con el CI roto puede decir `sigue`.
- Sin `--variables`, un ADR que se aparta de una variable de GitHub deja de contarse como sobrante: no se puede saber.
- Una fila nueva de «Cumplimiento» lleva su sección.

## Descartado

- **Una tabla de repositorios escrita a mano:** queda vieja con el siguiente commit.
- **Un enlace en cada fila:** gasta más al leer la página, y el título alcanza para encontrarla y comprobarla.
