# El CI en runners propios, con cada tarea donde se elija

Tema pendiente: **decidido en parte, sin construir**. El 2026-12-12 el usuario eligió correr el CI y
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
| Cada job lee su `runs-on` de una variable del repositorio, `runs-on: ${{ fromJSON(vars.RUNNER_<TAREA>) }}`, que vale `"ubuntu-latest"`, `"windows-latest"` o `"macos-latest"` para GitHub, o `["self-hosted", "linux"]`, `["self-hosted", "windows"]` o `["self-hosted", "macos"]` para un runner propio. En la matriz de `desktop` y `flet-desktop`, `systems` lee `RUNNER_DESKTOP_<SISTEMA>`. Consola la cambia con `gh variable set` | Propuesto |
| Sin valor por defecto: una variable que falta hace fallar el job, y `verificar.py --variables` comprueba que cada job tenga la suya, con un valor de su sistema, como ya hace con las `RELEASE_` | Propuesto |
| Un repositorio público también elige: no gasta cupo en GitHub, pero puede correr en un runner propio | Decidido |
| En un público con un runner propio, un pull request de cualquiera correría su código en la máquina. Al elegirlo, Consola activa la opción de GitHub que pide aprobar los workflows de los pull requests de todo colaborador externo, y no solo de los que contribuyen por primera vez, que es lo que viene por defecto | Propuesto |

### 2. En qué máquina está cada runner propio

Un runner pide las tareas a GitHub por HTTPS, de salida: no sirve nada, así que no necesita puertos
abiertos, dominio, proxy ni IPv6.

| Máquina | Runners que puede tener | Mínimo |
| :--- | :--- | :--- |
| PC de desarrollo | Linux, en una distro WSL propia (no `Testing`, que se rehace desde `clean.tar.gz`), y Windows | La tiene: 8 núcleos, 16 hilos y 16 GB, compartidos con el trabajo |
| Otra PC de la red | Linux, en WSL, y Windows | Windows 10 u 11 de 64 bits, virtualización en la BIOS, 4 núcleos, 16 GB (8 como mínimo), SSD de 150 GB, cable y siempre prendida |
| VPS con IPv4 propia | Linux | 4 núcleos, 8 GB y 100 GB; aparte de los de producción |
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
| Primera máquina | Un VPS para el runner de Linux, con Debian 13 y el mínimo de la tabla de máquinas |
| La corrida semanal de `ci.yml` ([repositorio.md](../repositorio.md#ci)) | Se queda: el OWASP Top 10 pide vigilar sin pausa las vulnerabilidades de los componentes ([A03:2025](https://top10.owasp.org/2025/A03_2025-Software_Supply_Chain_Failures)), y sin ella un repositorio sin commits no se vuelve a auditar. Arranca los 16 repositorios a la vez, el lunes a las 13:00 UTC: se mide el primer lunes en el runner propio, y si satura la máquina, cada repositorio pasa a una hora distinta |

### La máquina Linux

| Qué | Decisión |
| :--- | :--- |
| PostgreSQL y Valkey del job `server` | Sin Docker. La máquina tiene los paquetes de Debian que instala producción (`postgresql`, `postgresql-17-postgis-3`, `valkey-server`), y cada job levanta su propia instancia de cada uno en una carpeta temporal y un puerto libre (`initdb` y `pg_ctl`; `valkey-server --port`), y la borra al terminar. Lo hace un script de Canone que reemplaza los `services:` de la plantilla y sirve igual en GitHub, donde antes instala los paquetes |
| Sistema | Debian 13, como producción y la distro `Testing`. Antes se comprueba en `Testing` que `actions/setup-python` y las dependencias de Playwright funcionen ahí; si `setup-python` no da Python para Debian, lo instala uv |
| Permisos | El usuario del runner no tiene `sudo`. La base trae los paquetes que los jobs instalan con `apt` (`libegl1`, `xvfb`, los de Playwright y los de Flet), y esos pasos corren solo en GitHub, con `if: runner.environment == 'github-hosted'` |
| Disco | El runner es persistente, para conservar sus cachés, y un timer de systemd borra cada semana las versiones y cachés viejas |

### La máquina Windows

| Qué | Decisión |
| :--- | :--- |
| Cuenta | La que pone el runner, `NETWORK SERVICE`. Puede leer y cambiar `E:\Git`, que da permiso de modificar a «Usuarios autenticados»; se acepta, porque el código del CI es del usuario |
| `bash` | Los jobs usan `shell: bash`, y en la PC de desarrollo el primer `bash` del PATH es el de WSL (`C:\Windows\system32\bash.exe`). El programa pone `C:\Program Files\Git\bin` primero en el PATH del servicio, y la primera corrida comprueba que el job corre en Windows |
| Python | Antes se comprueba que `actions/setup-python` instale Python con la cuenta del runner; si no, lo instala uv |
| Build Tools | Las piden solo los `.exe` de los releases (`dumpbin` de `pyside6-deploy` y el compilador de Nuitka), y esas tareas van por defecto en GitHub, que las trae. El programa no las instala: comprueba que estén en la máquina que tome tareas de release. La PC de desarrollo tiene Visual Studio Build Tools 2022 con MSVC x64 |
| Cuándo está prendido | En la PC de desarrollo, solo cuando Consola lo arranca; en una PC dedicada, como servicio siempre prendido |
| Windows Update | Las horas activas cubren las horas en que se hace push, para que un reinicio no corte un job |
| Disco | Una tarea programada borra cada semana las versiones y cachés viejas |

## Propuestas abiertas

| Pregunta | Opciones | Recomendación |
| :--- | :--- | :--- |
| Registro | Un runner por repositorio en cada máquina (16) / pasar los privados a una organización y registrar uno para todos | 16, con el programa |
| Windows cuando se acaba el cupo | Pasar sus tareas a un runner propio de Windows / tarjeta en GitHub con un límite (hasta ~7 US$/mes) | Runner propio |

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

## Por verificar

- Que `runs-on` acepte `fromJSON(vars.X)` y que una variable que falta haga fallar el job.
- En la PC de desarrollo, si WSL apaga la distro del runner cuando nadie la usa, aunque corra
  systemd.
- El cobro de 0.002 US$ por minuto a los runners propios en privados, anunciado para marzo de 2026 y
  postergado: con este volumen serían ~8.6 US$/mes.
- Cuánto espera en la cola un job sin runner conectado (se lee 24 horas).
- La velocidad: correr el CI de un repositorio en el runner propio y compararlo con GitHub.

## Mientras tanto

percorso tiene la fase 9 en `main` (2026-12-12) sin CI ni `v0.1.6`: espera a este pendiente o a
que GitHub renueve los minutos.
