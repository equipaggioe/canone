# Equipo

La PC de quien desarrolla: las herramientas con las que edita, corre, compila y despliega las piezas de [stack.md](../stack.md).

## Proyecto

- Un equipo se prepara con un programa de Canone, como la máquina de una aplicación, un runner y la máquina de pruebas. Ninguna herramienta se instala a mano, y quien lo corre, como Consola, no instala ninguna por su cuenta.
- En Windows, `.\setup.ps1 status` dice cómo está cada herramienta, una por línea y en columnas separadas por tabuladores: la herramienta, `ok`, `missing` o `different`, la versión de Canone y la que hay. `.\setup.ps1 install [-Tools <herramienta>,...] [-Android <carpeta>] [-Flutter <carpeta>]` instala las que no están bien, todas o solo las de `-Tools`, y se puede repetir.
- El programa cubre todas las herramientas del equipo: Git, GitHub CLI, Python, Node, el JDK, PostgreSQL con PostGIS, OpenSSH, WSL, uv, pnpm, VS Code, el SDK de Android, Flutter, y restic y rest-server, con los que el equipo es la receptora de los respaldos ([despliegue.md](despliegue.md#respaldos)).
- Cada herramienta queda en la versión de [stack.md](../stack.md), también si había una más nueva: así un equipo compila igual que otro y que el CI. De Python y de PostgreSQL vale cualquier versión de su serie.
- De VS Code vale cualquier versión, y uno instalado no se toca: se actualiza solo, no compila nada, y su instalador no corre con VS Code abierto. Uno nuevo se instala en la cuenta de quien desarrolla.
- En el `.vscode/settings.json` de un repositorio, que git no guarda, `python.defaultInterpreterPath` es la carpeta del entorno, `${workspaceFolder}/<pieza>/.venv`, y no su ejecutable, que en Windows está en `Scripts/` y en Linux en `bin/`. Una configuración de `launch.json` no lleva `python`: usa ese mismo entorno.
- Un PostgreSQL de su serie no se toca, para no arriesgar sus bases. Uno nuevo lleva la contraseña `postgres` para la cuenta `postgres`, como la máquina de pruebas ([pruebas.md](pruebas.md#proyecto)).
- Un JDK anterior queda instalado, porque otro programa puede usarlo, pero `JAVA_HOME` y el `PATH` llevan al de Canone.
- El programa fija la dirección y el SHA-256 de cada archivo que baja, y no instala uno que no coincide.
- Se corre con la cuenta de quien desarrolla, y pide el administrador una sola vez, solo para lo que se instala para toda la máquina.
- En Windows, `ANDROID_HOME`, `ANDROID_AVD_HOME`, `FLUTTER_HOME` y su `PATH` son de la cuenta del usuario, no de la máquina.

Plantilla: [plantilla/equipo/](../plantilla/equipo/), con `setup.ps1`, para Windows x64, y `setup.sh`, para NixOS x64, que aplica `setup.nix`.

## NixOS

- `sudo bash setup.sh install [--tools <herramienta>,...] [--android <carpeta>] [--flutter <carpeta>] [<carpeta>]` instala todas las herramientas, o agrega las de `--tools` a las que el equipo ya tiene, y aplica lo que cambió en la configuración del equipo. Se puede repetir. La última carpeta es la de esa configuración, con un `flake.nix` que tiene el equipo por su nombre. Se dice la primera vez, y después el programa la recuerda, como las de Android y Flutter.
- Las herramientas que el equipo ya tiene se actualizan juntas, también con `--tools` vacío: salen de una sola copia de Canone. Con una herramienta van las que necesita, como PostgreSQL con PostGIS.
- La configuración del equipo es de quien desarrolla, y no nombra a Canone: el programa la lee y no escribe en ella. La versión de NixOS la dice su `flake.lock`, y es la de [stack.md](../stack.md).
- El programa escribe en `/etc/nixos/` un flake que amplía esa configuración con `setup.nix`. Si ahí hay un `flake.nix` de otro, se detiene sin tocarlo.
- `nixos-rebuild switch` sin `--flake` usa ese flake y conserva las herramientas. Con `--flake` y la carpeta de la configuración, las quita hasta volver a correr `setup.sh`. Un cambio en esa carpeta o en la de Canone lo aplica solo `setup.sh`: Nix guarda una copia, y no vuelve a mirarlas por su cuenta.
- Las dos carpetas pueden estar en un disco que se comparte con Windows, y su ruta no cambia. Las herramientas son de la cuenta que llama a `sudo`.
- `bash setup.sh status` dice cómo está cada herramienta, con las mismas líneas que `setup.ps1 status`, sin WSL, y con las versiones de la carpeta de Canone, no con las de la última instalación.
- El SDK de Android y Flutter escriben en su propia carpeta, así que son archivos de la cuenta y no del sistema: los baja `canone-equipo.service`, al aplicar la configuración y al arrancar, si no están en la versión de Canone.
- Git, OpenSSH, VS Code, Python, PostgreSQL y PostGIS son los de NixOS, estos tres en la serie de [stack.md](../stack.md). Lo demás es el archivo que publica cada proyecto, con su SHA-256.
- `nix-ld` está encendido, con las bibliotecas que piden Qt, Chromium y el emulador: lo que baja un proyecto está compilado para cualquier Linux, y sin él no abre en NixOS.
- `debootstrap` va siempre, con las llaves de Debian: el runner y la máquina de pruebas van en un Debian de `systemd-nspawn`, que en Windows es una distro de WSL.
- uv usa el Python que él baja, no el de NixOS: los paquetes de PyPI con partes compiladas no cargan en el de NixOS.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «Cada herramienta queda» | Que `setup.ps1` y `setup.nix` instalen las versiones de [stack.md](../stack.md) | [scripts/verificar.py](../scripts/verificar.py) `--canone` |
| Proyecto | «En Windows, `.\setup.ps1 status`» | Que `install`, sin `-Tools`, deja en `ok` cada herramienta salvo WSL, y que repetirlo no instala nada | `setup.ps1` en Windows, en [.github/workflows/equipo.yml](../.github/workflows/equipo.yml) de Canone |
| NixOS | «`sudo bash setup.sh install»<br>«Las herramientas que el equipo»<br>«La configuración del equipo»<br>«El programa escribe en»<br>«`nixos-rebuild switch` sin»<br>«`bash setup.sh status` dice» | Que un NixOS que no nombra a Canone queda solo con las herramientas elegidas, y con cada una en `ok` cuando el botón de Consola agrega las demás, también al repetirlo y después de un `nixos-rebuild switch`, que se aplica un cambio de su configuración, y que no se toca un `flake.nix` de otro. Con las herramientas abre una ventana de Qt, una página en Chromium y PostGIS, y en un disco NTFS funcionan git, pnpm y Consola, y se compila una app de Flutter para Android | [scripts/infra/equipo.sh](../scripts/infra/equipo.sh), en [.github/workflows/equipo.yml](../.github/workflows/equipo.yml) de Canone |
