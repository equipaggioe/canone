# Equipo

La PC de quien desarrolla: las herramientas con las que edita, corre, compila y despliega las piezas de [stack.md](../stack.md).

## Proyecto

- Un equipo se prepara con un programa de Canone, como la máquina de una aplicación, un runner y la máquina de pruebas. Ninguna herramienta se instala a mano, y quien lo corre, como Consola, no instala ninguna por su cuenta.
- `.\setup.ps1 status` dice cómo está cada herramienta, una por línea y en columnas separadas por tabuladores: la herramienta, `ok`, `missing` o `different`, la versión de Canone y la que hay. `.\setup.ps1 install -Tools <herramienta>,... [-Android <carpeta>] [-Flutter <carpeta>]` instala las que se piden y no están bien, y se puede repetir.
- El programa cubre todas las herramientas del equipo: Git, GitHub CLI, Python, Node, el JDK, PostgreSQL con PostGIS, OpenSSH, WSL, uv, pnpm, el SDK de Android, Flutter, y restic y rest-server, con los que el equipo es la receptora de los respaldos ([despliegue.md](despliegue.md#respaldos)).
- Cada herramienta queda en la versión de [stack.md](../stack.md), también si había una más nueva: así un equipo compila igual que otro y que el CI. De Python y de PostgreSQL vale cualquier versión de su serie.
- Un PostgreSQL de su serie no se toca, para no arriesgar sus bases. Uno nuevo lleva la contraseña `postgres` para la cuenta `postgres`, como la máquina de pruebas ([pruebas.md](pruebas.md#proyecto)).
- Un JDK anterior queda instalado, porque otro programa puede usarlo, pero `JAVA_HOME` y el `PATH` llevan al de Canone.
- El programa fija la dirección y el SHA-256 de cada archivo que baja, y no instala uno que no coincide.
- Se corre con la cuenta de quien desarrolla, y pide el administrador una sola vez, solo para lo que se instala para toda la máquina.
- `ANDROID_HOME`, `ANDROID_AVD_HOME`, `FLUTTER_HOME` y su `PATH` son de la cuenta del usuario, no de la máquina.

Plantilla: [plantilla/equipo/](../plantilla/equipo/), con `setup.ps1`, para Windows x64.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «Cada herramienta queda» | Que `setup.ps1` instale las versiones de [stack.md](../stack.md) | [scripts/verificar.py](../scripts/verificar.py) `--canone` |
| Proyecto | «`.\setup.ps1 status`» | Que `install` deja en `ok` cada herramienta salvo WSL, y que repetirlo no instala nada | `setup.ps1` en Windows, en [.github/workflows/equipo.yml](../.github/workflows/equipo.yml) de Canone |
