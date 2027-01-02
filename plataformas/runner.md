# Runner

Una máquina propia que corre los jobs de GitHub Actions de los repositorios privados, en lugar de las de GitHub. Qué job corre en ella lo elige cada repositorio ([repositorio.md](../repositorio.md#ci)).

## Proyecto

- Una máquina tiene un runner por repositorio, registrado solo en él: la cuenta de GitHub es personal, y un runner de una cuenta personal sirve a un solo repositorio.
- Un job pide el runner por las etiquetas que el runner trae, `self-hosted` y su sistema, y no por la máquina: dos máquinas del mismo sistema se reparten los jobs, y una cambia por otra sin tocar los repositorios.
- El runner se llama `<máquina>-linux` o `<máquina>-windows`: una PC tiene un runner de Linux en WSL y uno de Windows en el mismo repositorio, y con el mismo nombre uno reemplazaría al otro.
- El runner es el de GitHub, `actions/runner`, registrado en la versión que fijan `runner.py` y `runner.ps1`, y se actualiza solo.
- `sudo python3 runner.py install <dueño> <repositorio>... [--prepare] [--jobs <n>] [--memory <tope>]` registra un runner en cada repositorio y no toca nada más de la máquina, que tiene que estar preparada: si no lo está, se detiene, y con `--prepare` la prepara antes. Si el repositorio ya tenía uno en ella, borra antes su servicio y su carpeta y lo registra de nuevo, así que vuelve también uno que GitHub ya no tiene, `sudo python3 runner.py remove <dueño> <repositorio>...` da de baja el de cada repositorio y borra su servicio y su carpeta, y uno que se cortó se vuelve a correr, `sudo python3 runner.py list` nombra los repositorios que tienen su runner en la máquina, `sudo python3 runner.py prepare [--jobs <n>] [--memory <tope>]` prepara la máquina sin registrar ningún runner: instala lo que usan los jobs, deja `--jobs` y `--memory` y pone al día el entorno de los runners que ya tiene, y `sudo python3 runner.py status` dice, una línea por dato, cuántos jobs corre a la vez (`jobs <n>`), cuántos lugares están ocupados (`busy <n>`), cuántos jobs esperan uno (`waiting <n>`) y el estado del servicio de cada runner (`runner <repositorio> <estado>`, el de `systemctl is-active`). Los tokens de registro o de baja de GitHub llegan por la entrada estándar, uno por línea y en el orden de los repositorios.
- En Windows, `.\runner.ps1 install -Owner <dueño> -Repositories <repositorio>,... [-Prepare]`, `.\runner.ps1 remove -Owner <dueño> -Repositories <repositorio>,...` `.\runner.ps1 list`, `.\runner.ps1 prepare` y `.\runner.ps1 status` hacen lo mismo, en una consola de administrador, con el estado de cada servicio en minúsculas (`running`, `stopped`) `-Jobs <n>` en lugar de `--jobs` y `-Memory <tope>` en lugar de `--memory`, y cada runner va en `%ProgramData%\runner\<repositorio>\`. `.\runner.ps1 mode [-Manual]` cambia cuándo arrancan todos los runners de la PC (abajo, «Windows»).
- `remove --uninstall` (`-Uninstall` en Windows), después de dar de baja los runners, desinstala la máquina: le saca lo que `prepare` dejó para los runners. En Linux, la cuenta `runner` con su carpeta, `/usr/local/lib/runner/`, `runner-cleanup.timer`, `runner.slice`, `runner.conf` de `sysctl.d` y, en WSL, el `automount` apagado; en Windows, la tarea `runner-cleanup` y `%ProgramData%\runner\`. Los repositorios que se le dan son todos los que GitHub todavía tiene: el runner de otro repositorio que esté en la máquina se borra también, su servicio y su carpeta, sin darlo de baja, porque GitHub ya no lo tiene. Es el caso de una máquina que se dejó mientras no contestaba. Los paquetes y la swap, y Git for Windows y Python, se quedan: `prepare` no sabe si ya estaban.
- Una máquina Linux queda así:

```
/etc/
├── sysctl.d/
│   └── runner.conf                 vm.overcommit_memory = 1
├── fstab                           con la swap, fuera de un contenedor y de WSL
├── systemd/system/
│   ├── actions.runner.<dueño>-<repositorio>.<máquina>-linux.service
│   ├── actions.runner.<dueño>-<repositorio>.<máquina>-linux.service.d/
│   │   └── runner.conf             lo pone en runner.slice
│   ├── runner-cleanup.service
│   ├── runner-cleanup.timer
│   └── runner.slice                el tope de memoria de los runners
└── wsl.conf                        solo en WSL
/swapfile                           fuera de un contenedor y de WSL
/usr/local/lib/runner/
├── cleanup
├── job-started.sh                  espera un lugar libre
├── job-completed.sh                vacía la carpeta del job
└── slot.py
/var/lib/runner/                    la cuenta runner
├── _slots/                         un archivo por job a la vez
├── _tool/                          la caché de herramientas de todos los runners
├── android-sdk/
└── <repositorio>/                  el runner, con su .env y su _work/
```

Plantilla: [plantilla/runner/](../plantilla/runner/), con `runner.py`, que prepara la máquina Linux y registra y da de baja sus runners, y `runner.ps1`, que hace lo mismo en Windows.

## Jobs a la vez

- Una máquina Linux corre a la vez, sumando todos sus runners, los jobs que dice `--jobs`, 1 si no se da. Un job que encuentra los lugares ocupados espera en el paso «Set up job», y cuenta para su `timeout-minutes`.
- `ACTIONS_RUNNER_HOOK_JOB_STARTED`, en el `.env` de cada runner, corre `job-started.sh` antes de cada job: toma con `flock` uno de los archivos de `_slots/` y lo deja tomado hasta que termina el `Runner.Worker` del job, termine bien o muera. El proceso que lo guarda corre sin `RUNNER_TRACKING_ID`, porque el runner mata al terminar el job los procesos que llevan esa variable.
- Los que esperan toman lugar por orden de llegada. `runner.py first <run>...` (`first -Runs <run>,...` en Windows) pone antes que los demás los jobs de esas corridas, por el id que les da GitHub, en el orden dado y antes que los de un `first` anterior, y escribe el orden en que quedan. Vale también para una corrida cuyos jobs todavía no llegaron a la máquina. No detiene ningún job que ya corre.
- `first` ordena entre repositorios distintos: cada uno tiene un solo runner en la máquina, y cuál de sus propios jobs le da lo decide GitHub.
- Volver a correr `prepare`, o `install --prepare`, con otro `--jobs` lo cambia desde el siguiente job, sin reiniciar los runners.
- Una PC con Windows hace lo mismo con `-Jobs`: `job-started.ps1` deja un guardián, `slot.ps1`, que abre uno de los archivos de `%ProgramData%\runner\_slots\` solo para él y lo tiene abierto hasta que termina el `Runner.Worker.exe` del job; Windows lo cierra si el guardián muere. Lo crea WMI (`Win32_Process.Create`), fuera de los procesos del job y sin `RUNNER_TRACKING_ID`. `install` y `prepare` le dan a cada runner que ya está el `.env` con el hook, y reinician el que corre.

## Memoria

- Los jobs de una máquina toman a lo sumo, entre todos, lo que dice `--memory` (`-Memory` en Windows): un tamaño, como `4G` o `512M`, o un porcentaje de la memoria de la máquina, como `50%`; si no se da, el 90 %. Lo elige quien despliega, máquina por máquina: una dedicada a los runners les deja casi toda, y una PC que se usa para otras cosas, un tamaño fijo.
- En Linux, los runners y sus jobs corren en `runner.slice`, con el tope en `MemoryMax`: un job que pide más lo mata el kernel, y la máquina sigue contestando, con `sshd` y los runners. Sin el tope, un build de Gradle dejó sin memoria a una máquina de 4 GB y la dejó sin contestar hasta reiniciarla. La swap sigue disponible para los jobs. Un `.conf` en la carpeta `.d` del servicio de cada runner lo pone en el slice: `install` lo deja antes de arrancarlo, y `prepare` se lo da a cada runner que ya está y lo reinicia, como con su `.env`, así que corta el job que corre en ese momento. Un porcentaje es de la memoria que la máquina tiene al arrancar: cambiarla no pide correr `prepare`.
- Correr `prepare` de nuevo con otro `--memory` lo cambia en el momento, sin reiniciar los runners: `systemctl daemon-reload` no cambia el tope de un slice que ya corre, y `prepare` lo pone también con `systemctl set-property --runtime`, que deja su `.conf` en `/run/systemd/system.control/runner.slice.d/` hasta que la máquina arranca de nuevo ([comprobaciones/runner.md](../comprobaciones/runner.md)).
- En WSL, un porcentaje es de la memoria de WSL, que tiene su propio tope en el `.wslconfig` de Windows, no de la de la PC.
- En Windows, `job-started.ps1` mete el `Runner.Worker.exe` de cada job en un job object de Windows con nombre, `runner-memory`, que el primer job crea y los demás abren, con el tope en `JobMemoryLimit`. Lo que el job arranca después queda adentro. El tope cuenta la memoria que los procesos reservan, no solo la que usan, y un proceso que pide más recibe un error de falta de memoria, `OutOfMemoryException` en .NET, en vez de morir. Un porcentaje es de la memoria física de la PC al correr `prepare`. Un `-Memory` nuevo vale desde el siguiente job, que pone el tope de nuevo para todos. El hook compila con `Add-Type` el código del job object, `%ProgramData%\runner\memory.cs`.

## Disco

- Los runners de una máquina Linux comparten una sola caché de herramientas de las acciones `setup-*`, `/var/lib/runner/_tool/`, con `RUNNER_TOOL_CACHE` en el `.env` de cada runner. En Windows, cada runner tiene la suya.
- En Linux, `ACTIONS_RUNNER_HOOK_JOB_COMPLETED` corre `job-completed.sh` al terminar cada job y vacía su carpeta de trabajo: el siguiente job baja su commit de nuevo con `actions/checkout`, que igual borra lo que dejó el anterior, y las cachés de uv, pnpm, Gradle y pub quedan en la carpeta de la cuenta `runner`.
- Cada semana se borran, en cada herramienta de la caché, las versiones que no son la más nueva y no cambiaron en 30 días: en Linux con `runner-cleanup.timer`, y en Windows con la tarea programada `runner-cleanup`.

## Máquina

- Una máquina Linux es Debian 13, como la de producción ([despliegue.md](despliegue.md#máquina)).
- Los jobs corren con la cuenta `runner`, que no tiene `sudo`. La máquina ya tiene los paquetes que los pasos instalan con `apt` en GitHub ([repositorio.md](../repositorio.md#ci)).
- La máquina tiene lo que traen las de GitHub y usan los jobs de la plantilla: `git`, `gh`, `jq`, `curl`, `unzip`, `xz-utils` y `zip`; PostgreSQL 17 con PostGIS y Valkey para `services.py`; los paquetes que instala `playwright install-deps chromium` de la Playwright de [stack.md](../stack.md#fastapi), `libegl1` para Qt y los `linux_dependencies` de `flet --version --json` de la Flet de [stack.md](../stack.md#flet); y las herramientas de línea de comandos de Android con `platform-tools`, que deja aceptadas las licencias, y `ANDROID_HOME` en el `.env` de cada runner: sin ellas Flutter no encuentra el SDK. `flutter test --platform chrome` usa el Chromium de Debian, `chromium-headless-shell`, con `CHROME_EXECUTABLE` en el `.env` de cada runner: sin un navegador, Flutter no falla y el job se queda esperando ([comprobaciones/runner.md](../comprobaciones/runner.md)). `sdkmanager` corre con el Java de Debian, `openjdk-25-jre-headless`.
- Python es el `python3` de Debian 13, con `python3-dev`: uv usa solo el Python del sistema ([python.md](python.md#proyecto)), y es el de producción. `actions/setup-python` no tiene Python para Debian 13.
- Node, Java, uv, pnpm y Flutter los instala en cada job su acción `setup-*`, en la versión de [stack.md](../stack.md).
- Las instancias de PostgreSQL y de Valkey que dejan sus paquetes quedan apagadas: cada job levanta las suyas con `services.py`.
- `vm.overcommit_memory = 1`, como en producción ([despliegue.md](despliegue.md#valkey)).
- Una máquina sin swap recibe un archivo de swap de 4 GB, `/swapfile`, para que un pico de memoria de un job, como el de Gradle, no lo corte. En un contenedor y en WSL la swap es del anfitrión, y `runner.py` no la crea.

## Windows

- El runner corre como servicio de `NETWORK SERVICE`, la cuenta que pone el runner.
- Los jobs corren sus pasos con `bash`, el de Git for Windows: el `.env` de cada runner pone primero en el `PATH` `C:\Program Files\Git\bin`, porque el `bash.exe` de `System32` es el de WSL. `runner.ps1` instala Git for Windows si la PC no lo tiene.
- El `.env` de cada runner lleva `PSExecutionPolicyPreference=Bypass`: el runner corre `job-started.ps1` con PowerShell, y en Windows 10 y 11 la política de la máquina, sin definir, no deja correr scripts. La variable fija la política solo de los procesos del runner, como `-ExecutionPolicy Bypass` la de los scripts que `runner.ps1` lanza, y no cambia la de la PC ([comprobaciones/runner.md](../comprobaciones/runner.md)).
- Python es el 3.13 del sistema, en `C:\Program Files\Python313`, en el `PATH` del `.env`: uv usa solo el Python del sistema ([python.md](python.md#proyecto)), y `actions/setup-python` no instala sin permisos de administrador. `runner.ps1` lo instala si la PC no lo tiene.
- Las Build Tools con MSVC x64 están en la PC que toma jobs de un release: las piden `pyside6-deploy` y Nuitka para el `.exe`. `runner.ps1` no las instala; con `-Release` falla si no están.
- El servicio arranca con Windows, o, con `-Manual`, no arranca con Windows y la cuenta que corre `runner.ps1` lo arranca y lo detiene sin ser administradora. Lo elige quien despliega para todos los runners de la PC a la vez: `install` lo aplica también a un runner que ya estaba, y `mode` a todos sin registrar nada. En una PC dedicada arranca con Windows.

## WSL

- La distro es solo de los runners: `prepare` le apaga el `automount`, deja apagados PostgreSQL y Valkey y cambia `vm.overcommit_memory`.
- La distro no monta los discos de Windows: un job no lee ni cambia los archivos de la PC.
- WSL apaga una distro cuando no le queda una sesión abierta, aunque el runner corra como servicio: quien despliega mantiene una abierta mientras los runners deben correr.

## Contenedor

- En una PC con Linux, la máquina de los runners es un contenedor de `systemd-nspawn` con Debian 13, solo de los runners, por lo mismo que la distro de WSL: `runner.py` no toca la máquina del desarrollador.
- El contenedor arranca con systemd, sin usuarios propios, con la red y el nombre de la PC, como la distro de WSL, y con `/proc/sys` escribible para el `sysctl` de `prepare`. `vm.overcommit_memory` no es de un namespace: queda puesto también en la PC.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «registra un runner en cada repositorio», «`remove --uninstall`», «vm.overcommit_memory = 1» | Que `runner.py prepare` deja la cuenta `runner` sin `sudo`, los paquetes de la máquina con `gh` y con PostgreSQL y Valkey apagados, `vm.overcommit_memory = 1`, las herramientas de Android con `platform-tools` y sus licencias, la caché de herramientas compartida, los hooks de los jobs, el timer de la limpieza y `runner.slice` con su tope de memoria, y en un contenedor no crea swap; que `prepare` pone en `runner.slice` el servicio de un runner que ya está, que un `--memory` nuevo cambia el tope en el momento sin reiniciarlo y que uno que no es un tamaño ni un porcentaje se rechaza; que la limpieza borra, en cada herramienta, las versiones que no son la más nueva y no cambiaron en 30 días; que con `--jobs 1` un job espera al anterior y con `--jobs 2` corren dos y el tercero espera, que los que esperan toman lugar por llegada y antes los de `first`, que el proceso que guarda el lugar no lleva `RUNNER_TRACKING_ID`, y que `job-completed.sh` deja vacía la carpeta del job; que `status` cuenta los lugares ocupados y los jobs que esperan, que `list` nombra los repositorios con runner y `status` el estado de cada uno, que `prepare` deja la máquina lista sin registrar ningún runner, que un `remove` que se cortó después de sacar el servicio termina al volver a correrlo, y que `remove --uninstall` saca el runner de un repositorio que no se le da, sin darlo de baja, y deja la máquina sin la cuenta `runner`, sus scripts, su timer, `runner.slice` ni su `sysctl`, con los paquetes | `runner.py` en un Debian 13 con systemd, arrancado con `systemd-nspawn`, con [scripts/infra/runner.sh](../scripts/infra/runner.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
