# ADR-0352 · `setup.ps1` instala todo sin nombrar cada herramienta, y suma VS Code

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-30 los puntos 1 y 2. Se eligió al construirlo *(propuesta)*:
  los puntos 3 y 4
- **Fecha:** 2026-12-30
- **Alcance:** «Proyecto» de `equipo.md`, `plantilla/equipo/setup.ps1`, «Equipo» de `stack.md`, `verificar.py` y
  `equipo.yml`

## Contexto

En un equipo recién instalado todavía no hay Consola: `setup.ps1` se corre a mano, y pedía escribir las quince
herramientas en `-Tools`. VS Code, con el que se edita, se instalaba aparte.

## Decisión

1. `install` sin `-Tools` instala todas las herramientas que no están bien. Con `-Tools`, solo esas, como las pide
   Consola.
2. VS Code es una herramienta del equipo.
3. De VS Code vale cualquier versión, y uno instalado no se toca. `stack.md` dice solo cuál se instala donde no hay.
4. Se instala con el instalador de usuario, el que se actualiza sin pedir el administrador.

## Consecuencias

- `install` sin `-Tools` instala también WSL, que puede pedir reiniciar Windows.
- Dos equipos pueden tener versiones distintas de VS Code.
- En `setup.nix` falta VS Code.

## Descartado

- **Una versión mínima de VS Code:** el instalador se detiene si VS Code está abierto (`AppMutex` en su `code.iss`), y
  desde él se suele correr lo demás. El 2026-12-30, el equipo donde se desarrolla tenía el 1.147.0, y `stack.md`, el
  1.151.1: el programa habría fallado por algo que se arregla solo.
- **Un `-All`:** instalar todo es lo que se quiere en un equipo nuevo, y una opción más es algo más que recordar.
