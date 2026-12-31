# ADR-0356 · VS Code recibe la carpeta del entorno de Python, y no su ejecutable

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-31 el punto 1. Se eligió al construirlo *(propuesta)*: el
  punto 2
- **Fecha:** 2026-12-31
- **Alcance:** «Proyecto» de `equipo.md`

## Contexto

Los repositorios nombraban en `.vscode/settings.json` el ejecutable `.venv/Scripts/python.exe`, que solo existe en
Windows: en Linux es `.venv/bin/python`. Los repositorios están en un disco que usan los dos sistemas.

## Decisión

1. `python.defaultInterpreterPath` es la carpeta del entorno. La
   [referencia de VS Code](https://code.visualstudio.com/docs/python/settings-reference) admite una carpeta.
2. Una configuración de `launch.json` no lleva `python`, y así la ruta está en un solo lugar.

Comprobado el 2026-12-31 con VS Code 1.151.1 y la extensión de Python 2026.14.0:

| Ruta | Windows | Debian 13 |
| :--- | :--- | :--- |
| La carpeta `.venv` | Encuentra el entorno, y `launch.json` sin `python` corre con él | Igual |
| `.venv/Scripts/python.exe` | Lo encuentra | No lo encuentra, y no depura |

## Consecuencias

- Un repositorio que ya tiene un `.vscode/settings.json` con el ejecutable se corrige a mano: git no guarda esa carpeta.
- Un entorno elegido a mano en VS Code sigue por encima de esta ruta.

## Descartado

- **`windows` y `linux` en cada configuración de `launch.json`:** funciona, y repite la ruta en dos archivos.
