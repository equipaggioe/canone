# El CI en runners propios, con cada tarea donde se elija

Tema pendiente: **en construcción**. El 2026-12-12 el usuario eligió correr el CI y
los releases de los repositorios privados en runners propios, para no depender de los minutos que
GitHub da gratis, y que todo sea elegible e intercambiable. Se construye desde Canone, con su parte
en Consola.

## Qué se elige y cómo

Hay dos elecciones, independientes entre sí.

### 1. Dónde corre cada tarea

Una tarea es un job de `ci.yml` o de `release.yml` de un repositorio.

| Opción | Qué tareas puede tomar |
| :--- | :--- |
| GitHub | Linux, Windows y macOS. En un privado gasta el cupo |
| Runner propio de Linux | Las de Linux |
| Runner propio de Windows | Las de Windows |
| Runner propio de macOS | Las de macOS e iOS |

| Cómo se elige | Estado |
| :--- | :--- |
| Desde Consola, por repositorio y por tarea | Decidido |
| Cada job lee su `runs-on` de una variable del repositorio, `runs-on: ${{ fromJSON(vars.RUNNER_<JOB>) }}`, una por nombre de job (dos jobs con el mismo nombre en `ci.yml` y `release.yml` la comparten), que vale `"ubuntu-latest"`, `"windows-latest"` o `"macos-latest"` para GitHub, o `["self-hosted", "linux"]`, `["self-hosted", "windows"]` o `["self-hosted", "macos"]` para un runner propio. En la matriz de `desktop` y `flet-desktop`, `systems` lee `RUNNER_DESKTOP_<SISTEMA>`. Consola la cambia con `gh variable set` | Decidido |
| Sin valor por defecto: una variable que falta hace fallar el job, y `verificar.py --variables` comprueba que cada job tenga la suya, con un valor de su sistema, como ya hace con las `RELEASE_` | Decidido |
| Un repositorio público solo elige GitHub: en él, un pull request de cualquiera correría en la máquina. `verificar.py` lo rechaza | Decidido |

### 2. En qué máquina está cada runner propio

Un runner pide las tareas a GitHub por HTTPS, de salida: no sirve nada, así que no necesita puertos
abiertos, dominio, proxy ni IPv6.

| Máquina | Runners que puede tener | Mínimo |
| :--- | :--- | :--- |
| PC de desarrollo | Linux, en una distro WSL propia (no `Testing`, que se rehace desde `clean.tar.gz`), y Windows | La tiene: 8 núcleos, 16 hilos y 16 GB, compartidos con el trabajo |
| Otra PC de la red | Linux, en WSL, y Windows | Windows 10 u 11 de 64 bits, virtualización en la BIOS, 4 núcleos, 16 GB (8 como mínimo), SSD de 150 GB, cable y siempre prendida |
| VPS con IPv4 propia | Linux | Con `--jobs 1`, 2 núcleos, 4 GB y 50 GB; con `--jobs 2`, 8 GB, porque dos builds de Gradle juntos usan 6 a 8. Aparte de los de producción. Estimado, sin medir: la base, 4 GB; los 10 runners, 2.5 (medido en Windows, 246 MB cada uno); la caché de herramientas, 4; las de uv, pnpm, Gradle, pub y Chromium, 8 a 12; la carpeta del job, 1 a 3; el SDK de Android, 3 |
| VPS detrás de NAT, como TierHive | Linux | El mismo, en una KVM. Solo usa el puerto de SSH que reenvía el proveedor, para que Consola lo instale: ni el proxy del 80 y el 443, ni dominio, ni IPv6 |
| Mac | macOS | No hay |

| Cómo se elige | Estado |
| :--- | :--- |
| Desde Consola, con «Instalar runner» y «Quitar runner» en la máquina elegida | Decidido |
| Intercambiable sin tocar los repositorios: las tareas nombran una etiqueta (`linux`, `windows`), no una máquina. Con dos máquinas de la misma etiqueta, la libre toma la tarea | Decidido |

## Decidido

| Qué | Decisión |
| :--- | :--- |
| Reparto inicial | Las tareas de Linux, en un runner propio. Las de Windows y macOS, en GitHub: con Linux fuera usan ~1,400 de los 2,000 minutos |
| Instalación | Un programa de Canone, que corre Consola |
| Registro | Un runner por repositorio en cada máquina, que el programa registra en los 16. Sin organización |
| Windows cuando se acaba el cupo | Sus tareas pasan a un runner propio de Windows |
| Primera máquina | Un VPS para el runner de Linux, con Debian 13 y el mínimo de la tabla de máquinas |
| La corrida semanal de `ci.yml` ([repositorio.md](../repositorio.md#ci)) | Se queda: el OWASP Top 10 pide vigilar sin pausa las vulnerabilidades de los componentes ([A03:2025](https://top10.owasp.org/2025/A03_2025-Software_Supply_Chain_Failures)), y sin ella un repositorio sin commits no se vuelve a auditar. Arranca los 16 repositorios a la vez, el lunes a las 13:00 UTC: se mide el primer lunes en el runner propio, y si satura la máquina, cada repositorio pasa a una hora distinta |

### La máquina Linux

| Qué | Decisión |
| :--- | :--- |
| PostgreSQL y Valkey del job `server` | Sin Docker. La máquina tiene los paquetes de Debian que instala producción (`postgresql`, `postgresql-17-postgis-3`, `valkey-server`), y cada job levanta su propia instancia de cada uno en una carpeta temporal y un puerto libre (`initdb` y `pg_ctl`; `valkey-server --port`), y la borra al terminar. Lo hace un script de Canone que reemplaza los `services:` de la plantilla y sirve igual en GitHub, donde antes instala los paquetes |
| Sistema | Debian 13, como producción y la distro `Testing` |
| Python | El `python3` de Debian 13, el de producción: `python.md` pide `python-preference = "only-system"`, y uv no usa el Python que instala `setup-uv`. `actions/setup-python` corre solo en GitHub |
| Permisos | El usuario del runner no tiene `sudo`. La base trae los paquetes que los jobs instalan con `apt` (`libegl1`, `xvfb`, los de Playwright y los de Flet), y esos pasos corren solo en GitHub, con `if: runner.environment == 'github-hosted'` |
| Disco | Los runners comparten la caché de herramientas, cada job deja vacía su carpeta de trabajo, y un timer de systemd borra cada semana las versiones viejas de la caché |
| Jobs a la vez | Los que elige «Instalar runner» de Consola, `runner.py --jobs`, 1 si no se cambia (decidido el 2026-12-13). Un job que no encuentra lugar espera |
| Swap | 4 GB en un archivo, si la máquina no tiene |

### La máquina Windows

| Qué | Decisión |
| :--- | :--- |
| Cuenta | La que pone el runner, `NETWORK SERVICE`. Puede leer y cambiar `E:\Git`, que da permiso de modificar a «Usuarios autenticados»; se acepta, porque el código del CI es del usuario |
| `bash` | Los jobs usan `shell: bash`, y en la PC de desarrollo el runner toma el `bash` de WSL (`C:\Windows\system32\bash.exe`). El programa escribe en el `.env` del runner un `PATH` con `C:\Program Files\Git\bin` primero |
| Python | 3.13 del sistema, que `runner.ps1` instala si falta: `actions/setup-python` no instala sin permisos de administrador |
| Build Tools | Las piden solo los `.exe` de los releases (`dumpbin` de `pyside6-deploy` y el compilador de Nuitka), y esas tareas van por defecto en GitHub, que las trae. El programa no las instala: comprueba que estén en la máquina que tome tareas de release. La PC de desarrollo tiene Visual Studio Build Tools 2022 con MSVC x64 |
| Cuándo está prendido | En la PC de desarrollo, solo cuando Consola lo arranca; en una PC dedicada, como servicio siempre prendido |
| Windows Update | Las horas activas cubren las horas en que se hace push, para que un reinicio no corte un job |
| Disco | Una tarea programada borra cada semana las versiones y cachés viejas |

## Qué se construye

### El programa de Canone

- Instala la base que las máquinas de GitHub traen y una propia no. Linux: git, `jq`, `curl`,
  PostgreSQL con PostGIS, Valkey y los paquetes que los jobs instalan con `apt` en GitHub. Windows:
  Git for Windows, porque los jobs usan `bash`. La lista sale de leer los workflows; lo que falte
  aparece en las primeras corridas.
- En Linux, crea el usuario del runner, sin `sudo`.
- Descarga el runner de GitHub (`actions/runner`), lo registra con la etiqueta de su sistema en cada
  repositorio elegido y lo deja como servicio. El runner se actualiza solo.
- En WSL, desactiva el montaje de los discos de Windows (`/mnt/c`, `/mnt/e`) en `wsl.conf`.
- Quita un runner: lo da de baja en cada repositorio y borra el servicio.
- Python, Node, Java, uv, pnpm y Flutter no van en la base: los bajan las acciones `setup-*` con la
  versión de `stack.md`, y en un runner propio quedan en su caché.

### Consola

| Capacidad | Qué hace |
| :--- | :--- |
| Instalar runner | Corre el programa de Canone en la máquina elegida, por SSH como «Configurar VPS», o en esta PC |
| Quitar runner | Lo mismo, para dar de baja |
| Dónde corre | Muestra, por repositorio, cada tarea con su valor, y lo cambia |
| Publicar versión | Sin cambios: sigue `release.yml` con `gh run view` corra donde corra. Antes de crear el tag, avisa si una tarea del release apunta a un runner propio desconectado |

## Construido (2026-12-12)

| Qué | Dónde |
| :--- | :--- |
| El PostgreSQL y el Valkey de cada job, sin `services:` | `plantilla/scripts/services.py`, canónico con `server/`; el job `server` de `ci.yml` de la plantilla y de `infra.yml` de Canone |
| Los pasos con `sudo` (`apt`, `playwright install-deps`, KVM), solo en GitHub | `ci.yml` y `release.yml` de la plantilla |
| La comprobación de los dos puntos anteriores y de la copia de `services.py` | `verificar.py`, en cada repositorio y con `--canone` en la plantilla |
| El programa de la máquina Linux: base, cuenta `runner`, registro por repositorio, servicio, limpieza semanal y WSL | `plantilla/runner/runner.py`, con su prueba `scripts/infra/runner.sh`. El 2026-12-13, en un Debian 13 nuevo de systemd-nspawn, registró `machine-linux` en un repositorio privado de prueba, corrió el job `server` de la plantilla (488 pruebas, Python 3.13.5 de Debian, cuenta sin `sudo`) y lo dio de baja |
| El `runs-on` de cada job desde `RUNNER_<JOB>`, la matriz de escritorio desde `RUNNER_DESKTOP_<SISTEMA>` y `setup-python` solo en GitHub | `ci.yml` y `release.yml` de la plantilla; `verificar.py` comprueba el `runs-on`, y con `--variables` cada `RUNNER_`, y solo GitHub en un repositorio público |
| El programa de la PC Windows: Git for Windows, Python 3.13, registro por repositorio como servicio de `NETWORK SERVICE`, `-Manual`, `-Release`, horas activas y limpieza semanal | `plantilla/runner/runner.ps1`. El 2026-12-13, desde Consola, la 2.339.0 registró el runner pero no creó su servicio ([actions/runner#4929](https://github.com/actions/runner/issues/4929)); ahora registra la 2.338.2 y falla si el servicio no existe. Ese mismo día, desde Consola, registró `DESKTOP-1-windows` en un repositorio privado de prueba con su servicio, quedó conectado en GitHub, y `remove` lo dio de baja y borró su servicio y su carpeta |
| En GitHub, el job `server` corre en `debian:trixie`, con PostGIS 3.5.2, Valkey 8.1.1 y Python 3.13 de Debian, como producción: sin él, Ubuntu 26.04 daba PostGIS 3.7.0 y Valkey 9.0.6 (decidido el 2026-12-13) | `ci.yml` de la plantilla, `services.py` como root, y `verificar.py` |
| Las convenciones | `plataformas/runner.md`, «CI» de `repositorio.md` y el bloque «Runner» de `stack.md` |
| La migración de banditore, cadenza, concordia, equipaggio, percorso, posta, presenze, raccolta, servizio y consola, y sus variables `RUNNER_` en GitHub: Linux al runner propio, Windows y macOS en GitHub, y consola, pública, todo en GitHub (2026-12-13). Los jobs de Linux de los privados esperan en la cola hasta que el VPS tenga su runner | Cada repositorio; `verificar.py --variables` no da ningún incumplimiento de los runners. El job `canone` de servizio sigue con `OWNER/canone` y sin `--variables` |
| Los jobs a la vez de la máquina (`--jobs`), la caché de herramientas compartida, la carpeta del job vacía al terminar y la swap (2026-12-13). `scripts/infra/runner.sh` prueba los hooks con un `Runner.Worker` simulado. Con GitHub, en un Debian 13 de `systemd-nspawn` con `--jobs 1` y dos repositorios privados de prueba, ya borrados: los dos jobs se lanzaron juntos, uno esperó («The 1 slots of the machine are busy») y arrancó 2 s después de que terminó el otro; los dos usaron Node de `/var/lib/runner/_tool/`, bajado una sola vez, y sus carpetas quedaron vacías. La swap no se probó: en `systemd-nspawn` y en WSL no se crea | `plantilla/runner/runner.py`; «Jobs a la vez en la máquina» de «Instalar runner», en Consola |
| «Instalar runner», «Quitar runner», «Runners de esta PC» (mantiene viva la distro de WSL siguiendo su journal), «Dónde corre» y el aviso de «Publicar versión» | Consola, `services/tasks/runners.py`; sin probar el registro contra GitHub |

## Estado (verificado 2026-12-12)

| Qué | Estado |
| :--- | :--- |
| Bloqueo | Desde el 2026-12-12 ningún job de los privados arranca: GitHub responde «recent account payments have failed or your spending limit needs to be increased». La cuenta no tiene tarjeta: no cobra, bloquea. Sin CI no corre `release.yml`, y «Publicar versión» de Consola no tiene qué firmar ni desplegar |
| Cupo | 2,000 minutos al mes para todos los privados juntos; un minuto de Windows cuenta doble y uno de macOS, diez. Los públicos no gastan |
| Repositorios | Privados: banditore, cadenza, concordia, ensayo, equipaggio, forziere, navetta, parametri, percorso, posta, presenze, prova, pze, raccolta, servizio y vettore. Públicos: canone, canone-pruebas, consola y nixos |
| Cuenta | `equipaggioe` es una cuenta personal (`gh api users/equipaggioe`): un runner se registra en un solo repositorio |
| Windows en el CI | equipaggio, posta y percorso corren las pruebas de `desktop/` en `windows-latest` en cada push; percorso, porque sus licencias leen el MachineGuid. Solo necesitan Python, uv y Chromium: no compilan |
| Windows en los releases | Los `.exe` de `pyside6-deploy` necesitan `dumpbin` de las Build Tools. La PC de desarrollo tiene Visual Studio Build Tools 2022. Ningún repositorio usa Inno Setup (`flet-desktop` en Windows) |
| Android | Ningún repositorio corre el emulador del job `android`, que necesita KVM |
| TierHive | En la prueba del 2026-12-10, el proveedor estaba en alfa, sin SLA ni API, y la VPS quedó inactiva una vez sin aviso. Para el CI basta: si se cae, sus tareas pasan a GitHub desde Consola |
| Dónde fija Canone el runner hoy | `runs-on` de cada job de `plantilla/.github/workflows/ci.yml` y `release.yml`, fijo en `ubuntu-latest`, `windows-latest` o `macos-latest` |

### Consumo

Suma de la duración de cada job, redondeada al minuto, con `gh api .../actions/runs/{id}/jobs`. La
API de facturación pide el permiso `user`, que el `gh` de esta máquina no tiene.

| Mes | Linux | Windows | macOS | Cupo usado |
| :--- | ---: | ---: | ---: | ---: |
| Octubre | 183 | 23 | 12 | 349 |
| Noviembre | 957 | 82 | 0 | 1,121 |
| Diciembre, del 1 al 12 | 1,658 | 272 | 0 | 2,202 |
| Diciembre, proyectado a 31 días | ~4,280 | ~700 | 0 | ~5,680 |

Crece cada mes porque más repositorios entran al CI. Al ritmo de diciembre, todo en GitHub pagando el
excedente costaría ~21 US$/mes (Linux a 0.006 y Windows a 0.010 por minuto, menos el cupo); con
Linux en un runner propio, Windows y macOS caben en el cupo y solo se paga la máquina. Al ritmo de
noviembre todo cabe en el cupo.

## Pruebas (2026-12-12)

Con un repositorio privado de prueba, ya borrado, un runner de Linux en la distro `Testing` y uno de
Windows en la PC de desarrollo, corrido con la cuenta del usuario.

| Qué | Resultado |
| :--- | :--- |
| Cuenta bloqueada | Los jobs en runners propios corren en un privado aunque GitHub bloquee los suyos por el cupo |
| `runs-on: ${{ fromJSON(vars.X) }}` | Toma el runner de la variable. Si la variable falta, el job no se crea y la corrida falla: «This run likely failed because of a workflow file issue» |
| `actions/setup-python` en Debian 13 | Falla: «The version '3.13' with architecture 'x64' was not found for debian 13» |
| `actions/setup-python` en Windows sin administrador | Falla al borrar claves de `HKEY_LOCAL_MACHINE`: «PermissionDenied» |
| Python de uv | En los dos, `setup-uv` con `python-version: "3.13"` y `uv run --no-project python` dan Python 3.13.5 |
| `bash` en Windows | Sin cambios, el runner toma el de WSL y el paso falla. Con el `PATH` del `.env` del runner, toma el de Git (`MINGW64_NT-10.0-19045`) |
| PostgreSQL y Valkey por job | Con los paquetes de Debian 13, `initdb`, `pg_ctl`, `CREATE EXTENSION postgis` (PostGIS 3.5.2, PostgreSQL 17) y `valkey-server --port` responden en 5 s, casi todo de `initdb`. Valkey avisa que falta `vm.overcommit_memory = 1`, que la base de la máquina tiene que poner, como en producción |
| Playwright en Debian 13 | Playwright 1.66 abre Chromium headless con los paquetes de `setup.sh` |
| Runner en WSL | Al cerrarse la última sesión, WSL apaga la distro aunque el runner corra como servicio de systemd, y el runner queda desconectado |

## Por verificar

- `actions/setup-python` con `NETWORK SERVICE`: instalar el servicio pide una consola de
  administrador. Con uv no hace falta.
- Cuánto espera en la cola un job sin runner conectado (se lee 24 horas).
- El cobro de 0.002 US$ por minuto a los runners propios en privados, anunciado para marzo de 2026 y
  postergado: con este volumen serían ~8.6 US$/mes.
- La velocidad contra GitHub: con la cuenta bloqueada no se puede correr el mismo job allá.

## Mientras tanto

percorso tiene la fase 9 en `main` (2026-12-12) sin CI ni `v0.1.6`: espera a este pendiente o a
que GitHub renueve los minutos.
