# Runner

Una máquina propia que corre los jobs de GitHub Actions de los repositorios privados, en lugar de las de GitHub. Qué job corre en ella lo elige cada repositorio ([repositorio.md](../repositorio.md#ci)).

## Proyecto

- Una máquina tiene un runner por repositorio, registrado solo en él: la cuenta de GitHub es personal, y un runner de una cuenta personal sirve a un solo repositorio.
- Un job pide el runner por las etiquetas que el runner trae, `self-hosted` y su sistema, y no por la máquina: dos máquinas del mismo sistema se reparten los jobs, y una cambia por otra sin tocar los repositorios.
- El runner se llama `<máquina>-linux` en Linux: una PC tiene un runner de Linux en WSL y uno de Windows en el mismo repositorio, y con el mismo nombre uno reemplazaría al otro.
- El runner es el de GitHub, `actions/runner`, registrado en la versión que fija `runner.py`, y se actualiza solo.
- `sudo python3 runner.py install <dueño> <repositorio>...` prepara la máquina y registra un runner en cada repositorio que todavía no lo tiene en ella, y `sudo python3 runner.py remove <dueño> <repositorio>...` da de baja el de cada repositorio y borra su servicio y su carpeta. Los tokens de registro o de baja de GitHub llegan por la entrada estándar, uno por línea y en el orden de los repositorios.
- Una máquina Linux queda así:

```
/etc/
├── sysctl.d/
│   └── runner.conf                 vm.overcommit_memory = 1
├── systemd/system/
│   ├── actions.runner.<dueño>-<repositorio>.<máquina>-linux.service
│   ├── runner-cleanup.service
│   └── runner-cleanup.timer
└── wsl.conf                        solo en WSL
/usr/local/lib/runner/
└── cleanup
/var/lib/runner/                    la cuenta runner
├── android-sdk/
└── <repositorio>/                  el runner, con su .env y su _work/
```

Plantilla: [plantilla/runner/](../plantilla/runner/), con `runner.py`, que prepara la máquina Linux y registra y da de baja sus runners.

## Disco

- El runner es persistente: conserva entre jobs la caché de herramientas de las acciones `setup-*`.
- `runner-cleanup.timer` borra cada semana, en cada herramienta de esa caché, las versiones que no son la más nueva y no cambiaron en 30 días.

## Máquina

- Una máquina Linux es Debian 13, como la de producción ([despliegue.md](despliegue.md#máquina)).
- Los jobs corren con la cuenta `runner`, que no tiene `sudo`. La máquina ya tiene los paquetes que los pasos instalan con `apt` en GitHub ([repositorio.md](../repositorio.md#ci)).
- La máquina tiene lo que traen las de GitHub y usan los jobs de la plantilla: `git`, `jq`, `curl`, `unzip`, `xz-utils` y `zip`; PostgreSQL 17 con PostGIS y Valkey para `services.py`; los paquetes que instala `playwright install-deps chromium` de la Playwright de [stack.md](../stack.md#fastapi), `libegl1` para Qt y los `linux_dependencies` de `flet --version --json` de la Flet de [stack.md](../stack.md#flet); y las herramientas de línea de comandos de Android, con `ANDROID_HOME` en el `.env` de cada runner.
- Python es el `python3` de Debian 13, con `python3-dev`: uv usa solo el Python del sistema ([python.md](python.md#proyecto)), y es el de producción. `actions/setup-python` no tiene Python para Debian 13.
- Node, Java, uv, pnpm y Flutter los instala en cada job su acción `setup-*`, en la versión de [stack.md](../stack.md).
- Las instancias de PostgreSQL y de Valkey que dejan sus paquetes quedan apagadas: cada job levanta las suyas con `services.py`.
- `vm.overcommit_memory = 1`, como en producción ([despliegue.md](despliegue.md#valkey)).

## WSL

- La distro no monta los discos de Windows: un job no lee ni cambia los archivos de la PC.

## Cumplimiento

| Convención | Herramienta |
| :--- | :--- |
| Que `runner.py install` deja la cuenta `runner` sin `sudo`, los paquetes de la máquina con PostgreSQL y Valkey apagados, `vm.overcommit_memory = 1`, las herramientas de Android y el timer de la limpieza, y que la limpieza borra, en cada herramienta, las versiones que no son la más nueva y no cambiaron en 30 días | `runner.py` en un Debian 13 con systemd, arrancado con `systemd-nspawn`, con [scripts/infra/runner.sh](../scripts/infra/runner.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
