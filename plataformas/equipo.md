# Equipo

La PC de quien desarrolla: las herramientas con las que edita, corre, compila y despliega las piezas de [stack.md](../stack.md).

## Proyecto

- Un equipo se prepara con un programa de Canone, como la máquina de una aplicación, un runner y la máquina de pruebas. Ninguna herramienta se instala a mano, y quien lo corre, como Consola, no instala ninguna por su cuenta.
- En Windows, `.\setup.ps1 status` dice cómo está cada herramienta, una por línea y en columnas separadas por tabuladores: la herramienta, `ok`, `missing` o `different`, la versión de Canone y la que hay. `.\setup.ps1 install [-Tools <herramienta>,...] [-Android <carpeta>] [-Flutter <carpeta>]` instala las que no están bien, todas o solo las de `-Tools`, y se puede repetir.
- El programa cubre todas las herramientas del equipo: Git, GitHub CLI, Python, Node, el JDK, PostgreSQL con PostGIS, OpenSSH, WSL, uv, pnpm, VS Code, el SDK de Android, Flutter, y restic y rest-server, con los que el equipo es la receptora de los respaldos ([despliegue.md](despliegue.md#respaldos)).
- Cada herramienta queda en la versión de [stack.md](../stack.md), también si había una más nueva: así un equipo compila igual que otro y que el CI. De Python y de PostgreSQL vale cualquier versión de su serie.
- De VS Code vale cualquier versión, y uno instalado no se toca: se actualiza solo, no compila nada, y su instalador no corre con VS Code abierto. Uno nuevo se instala en la cuenta de quien desarrolla.
- Un PostgreSQL de su serie no se toca, para no arriesgar sus bases. Uno nuevo lleva la contraseña `postgres` para la cuenta `postgres`, como la máquina de pruebas ([pruebas.md](pruebas.md#proyecto)).
- Un JDK anterior queda instalado, porque otro programa puede usarlo, pero `JAVA_HOME` y el `PATH` llevan al de Canone.
- El programa fija la dirección y el SHA-256 de cada archivo que baja, y no instala uno que no coincide.
- Se corre con la cuenta de quien desarrolla, y pide el administrador una sola vez, solo para lo que se instala para toda la máquina.
- En Windows, `ANDROID_HOME`, `ANDROID_AVD_HOME`, `FLUTTER_HOME` y su `PATH` son de la cuenta del usuario, no de la máquina.

Plantilla: [plantilla/equipo/](../plantilla/equipo/), con `setup.ps1`, para Windows x64, y `setup.nix`, para NixOS x64.

## NixOS

- Un equipo con NixOS importa `setup.nix` desde su configuración, que está en un repositorio de quien desarrolla: Canone da las herramientas, y ese repositorio, lo demás del equipo. Ningún programa escribe en él.
- El `flake.nix` de ese repositorio toma Canone como una entrada con `flake = false`, y su `flake.lock` dice con qué versión: `nix flake update canone` trae la nueva, y `nixos-rebuild switch` la instala.
- `canone.user` dice la cuenta de quien desarrolla. `canone.android` y `canone.flutter`, las carpetas del SDK de Android y de Flutter, si no son `~/Android/Sdk` y `~/flutter`.
- `nixos-rebuild switch` deja todas las herramientas, y `canone-equipo status` dice cómo está cada una, con las mismas líneas que `setup.ps1 status`, sin WSL ni VS Code, que `setup.nix` todavía no instala.
- El SDK de Android y Flutter escriben en su propia carpeta, así que son archivos de la cuenta y no del sistema: los baja `canone-equipo.service`, al aplicar la configuración y al arrancar, si no están en la versión de Canone.
- Git, OpenSSH, Python, PostgreSQL y PostGIS son los de NixOS, en la serie de [stack.md](../stack.md). Lo demás es el archivo que publica cada proyecto, con su SHA-256.
- `nix-ld` está encendido, con las bibliotecas que piden Qt, Chromium y el emulador: lo que baja un proyecto está compilado para cualquier Linux, y sin él no abre en NixOS.
- uv usa el Python que él baja, no el de NixOS: los paquetes de PyPI con partes compiladas no cargan en el de NixOS.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «Cada herramienta queda» | Que `setup.ps1` y `setup.nix` instalen las versiones de [stack.md](../stack.md) | [scripts/verificar.py](../scripts/verificar.py) `--canone` |
| Proyecto | «En Windows, `.\setup.ps1 status`» | Que `install`, sin `-Tools`, deja en `ok` cada herramienta salvo WSL, y que repetirlo no instala nada | `setup.ps1` en Windows, en [.github/workflows/equipo.yml](../.github/workflows/equipo.yml) de Canone |
| NixOS | «`nixos-rebuild switch` deja» | Que un NixOS que importa `setup.nix` queda con cada herramienta en `ok`, que repetirlo no baja nada, y que con ellas abre una ventana de Qt, una página en Chromium y PostGIS, y compila una app de Flutter para Android | [scripts/infra/equipo.sh](../scripts/infra/equipo.sh), en [.github/workflows/equipo.yml](../.github/workflows/equipo.yml) de Canone |
