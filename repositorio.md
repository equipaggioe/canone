# Estructura y git

Lo que aplica al repositorio de cualquier aplicación, tenga las piezas que tenga.

## Carpetas de primer nivel

El nombre de una pieza dice **dónde corre**, nunca con qué está hecha:

```
<dónde corre>[-<a quién sirve>]
```

El segundo término aparece solo cuando hay más de una pieza en el mismo lugar, y es una palabra del dominio. Un producto con una sola web tiene `web/`; uno con tres tiene `web/`, `web-vendor/` y `web-driver/`.

| Carpeta | Qué es |
| :--- | :--- |
| `server/` | El backend |
| `web/` | La web del usuario del producto |
| `panel/` | La web de la operación interna |
| `landing/` | El sitio público de presentación |
| `mobile/` | Cliente instalable en un teléfono |
| `desktop/` | Cliente instalable en una computadora |
| `packages/` | Código compartido entre piezas, como paquete instalable y no copiado. Dentro, el nombre es el del dominio a secas: `packages/mobile/`, `packages/protocol/` |
| `docs/` | `arquitectura/`, `adr/`, `planes/`, `referencia/` y su `README.md`. Nada más — ver [documentacion.md](documentacion.md) |
| `scripts/` | Lo que es del repositorio entero |
| `brand/` | Logo y colores del producto, con los colores en `tokens/` ([transversal.md](plataformas/transversal.md#tema)). No es una pieza: no corre en ningún lado y lo leen las piezas ([ADR-0017](adr/0017-la-marca-vive-en-brand.md)) |
| `<pieza en Java>/` | Una pieza en Java de [java.md](plataformas/java.md), con el nombre de su jar |

`panel/` y `landing/` son las dos excepciones al patrón, y lo son porque la industria ya las nombra así: un *admin panel* es la interfaz interna de gestión y una *landing page* es el sitio público. `backoffice/` es sinónimo de `panel/` y no se usa; `frontend/`, `pwa/`, `flet_app/` y `app/` nombran la tecnología o nada, y tampoco.

Una pieza en Java tampoco sigue el patrón: la carpeta lleva el nombre de su jar, que es también el de su unidad ([java.md](plataformas/java.md#proyecto)).

Un cliente que se instala es `mobile/` o `desktop/` según dónde se instala, no según con qué está construido: Flet en un teléfono es `mobile/` y Flet en una computadora es `desktop/`.

Lo de una sola pieza va dentro de ella, no en `scripts/`.

Cómo queda el servidor y cómo llega una versión a él está en [plataformas/despliegue.md](plataformas/despliegue.md).

## Archivos del raíz

| Archivo | Contenido |
| :--- | :--- |
| `README.md` | Qué es el producto, si está en desarrollo o en producción, qué piezas tiene, cómo se levanta cada una, enlace a `docs/` y a Canone |
| `.gitignore` | Solo lo que no es de ninguna plataforma. Cada pieza tiene el suyo |
| `.gitattributes` | Se copia sin editar |
| `.github/workflows/ci.yml` | Un job por pieza que el repositorio tenga |
| `.github/workflows/release.yml` | Con cada tag, un job para el artefacto del servidor y la web, y uno por cada instalable ([despliegue.md](plataformas/despliegue.md#versiones)) |
| `.canone/revisiones.json` | Lo que se revisó del repositorio contra Canone, si se revisó. Lo escribe `scripts/revisar.py` de Canone, y no se edita a mano |
| `permissions` | Las funciones de `Permissions-Policy` que usa la app, una por línea, con el nombre que lleva `FEATURES` de `deploy.py` ([despliegue.md](plataformas/despliegue.md#caddy)). Sin el archivo, la app no permite ninguna |

El estado va en una línea sola, `Estado: en desarrollo` o `Estado: en producción`, y es el único lugar donde se declara. De él depende qué compatibilidad se permite ([principios.md](principios.md#compatibilidad)).

### `.gitignore`

Uno por plataforma, en la carpeta de la pieza:

| Archivo | Plantilla |
| :--- | :--- |
| Raíz | [plantilla/.gitignore](plantilla/.gitignore) |
| Cada pieza Python — `server/`, Flet, Qt | [plantilla/python/.gitignore](plantilla/python/.gitignore) |
| Cada superficie SvelteKit | [plantilla/sveltekit/.gitignore](plantilla/sveltekit/.gitignore) |
| Cada app Flutter | [plantilla/flutter/.gitignore](plantilla/flutter/.gitignore) |
| Cada app Android | [plantilla/android/.gitignore](plantilla/android/.gitignore) |

Lo propio del repositorio se agrega al archivo de su pieza, con un comentario que diga por qué. El raíz no cubre a las piezas: `verificar.py` falla si una carpeta con `package.json` no ignora `node_modules/`.

## Scripts de shell

- Un script de `sh` con `set -e` no niega un comando con `!`: POSIX ignora `-e` en un comando que empieza con `!`, así que si el comando tiene éxito la línea no corta el script y la comprobación nunca falla. Se niega con `if <comando>; then exit 1; fi`. [POSIX.1-2024, *set*](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)

## Git

- Todo cambio va a la rama `main`, también uno grande ([ADR-0290](adr/0290-todo-cambio-va-a-main.md)).
- Un commit hace una cosa.
- El mensaje empieza con un título corto, de hasta 50 caracteres, sigue una línea en blanco y después el cuerpo. [Git 2.56.1, git-commit, *DISCUSSION*](https://raw.githubusercontent.com/git/git/v2.56.1/Documentation/git-commit.adoc).
- El título no lleva punto final. [Git 2.56.1, SubmittingPatches, *Describe your changes well*](https://raw.githubusercontent.com/git/git/v2.56.1/Documentation/SubmittingPatches).
- El cambio se describe en imperativo, como una orden al código: «Quita Faker del motor», no «Quité Faker» ni «El motor deja Faker». [Git 2.56.1, SubmittingPatches, *Describe your changes well*](https://raw.githubusercontent.com/git/git/v2.56.1/Documentation/SubmittingPatches).
- El cuerpo explica el problema que resuelve el cambio, por qué la solución es mejor y las alternativas descartadas, si las hubo. [Git 2.56.1, SubmittingPatches, *Describe your changes well*](https://raw.githubusercontent.com/git/git/v2.56.1/Documentation/SubmittingPatches).
- El cuerpo describe en presente lo que hace el código sin el cambio. [Git 2.56.1, SubmittingPatches, *Describe your changes well*](https://raw.githubusercontent.com/git/git/v2.56.1/Documentation/SubmittingPatches).

## CI

Un job por pieza, y solo por las piezas que existen. Lo que corre cada job está solo en la plantilla del workflow; la página de cada plataforma nombra las comprobaciones en su tabla «Cumplimiento».

El workflow corre con cada push a `main`, con cada pull request y una vez por semana, aunque no haya commits, para que una vulnerabilidad publicada después del último commit no pase sin verse ([ADR-0019](adr/0019-el-ci-corre-cada-semana-aunque-no-haya-commits.md)). La plantilla es [plantilla/.github/workflows/ci.yml](plantilla/.github/workflows/ci.yml).

Cada workflow da al token `contents: read`, y solo el job que sube archivos a un release pide `contents: write`: `ci.yml`, llamado desde `release.yml`, hereda sus permisos.

Los workflows usan las acciones y los contenedores de [stack.md](stack.md#ci).

Cada job corre donde dice la variable `RUNNER_<JOB>` del repositorio, con el nombre del job en mayúsculas y `_` por `-`: `runs-on: ${{ fromJSON(vars.RUNNER_<JOB>) }}`. Vale `"ubuntu-latest"`, `"windows-latest"` o `"macos-latest"` para una máquina de GitHub, o `["self-hosted", "linux"]`, `["self-hosted", "windows"]` o `["self-hosted", "macos"]` para un [runner propio](plataformas/runner.md), siempre del sistema que el job necesita. Dos jobs con el mismo nombre en `ci.yml` y `release.yml` comparten la variable. La matriz de escritorio de `release.yml` toma de `systems` el runner de cada sistema que se publica, de `RUNNER_DESKTOP_<SISTEMA>`.

- No hay valor por defecto: una variable que falta hace fallar la corrida, y `verificar.py --variables` falla si un job no tiene la suya o si una `RUNNER_` no es de ningún job.
- Un repositorio público solo corre en GitHub: en él, el pull request de cualquiera correría en la máquina propia.
- Un job no lleva `name:`: su nombre es su clave, que dice lo que hace en inglés y en pocas palabras, como `packages-mobile`. Es parte del código y no se traduce, y así GitHub, los registros y una herramienta que muestra los jobs, como Consola, lo nombran igual.

Un job corre igual en una máquina de GitHub y en un runner propio, que no tiene Docker ni `sudo`:

- Un job no usa `services:`. El PostgreSQL y el Valkey del job `server` los levanta `scripts/services.py`, con los paquetes de la máquina, en una carpeta temporal y un puerto libre, y los borra al terminar.
- Un paso que instala con `sudo` corre solo en GitHub, con `if: runner.environment == 'github-hosted'`: el runner propio ya tiene esos paquetes.
- En GitHub, el job `server` corre en el contenedor `debian:trixie`, que instala con `apt` los paquetes de Debian 13 que usa: así tiene PostgreSQL, PostGIS, Valkey y Python en las versiones de producción, como un runner propio ([stack.md](stack.md#versiones)). Las máquinas de GitHub son Ubuntu, con otras versiones de esos paquetes.
- Un contenedor corre solo en GitHub, con la condición sobre la variable de su job: `container: ${{ startsWith(vars.RUNNER_<JOB>, '"') && 'debian:trixie' || '' }}`.
- `actions/setup-python` corre solo en GitHub, con la misma condición: el runner propio usa el Python de su sistema ([runner.md](plataformas/runner.md#máquina)).

`ci.yml` lleva el job `canone`, que corre `scripts/verificar.py` de Canone con las variables del repositorio: sin él, nadie comprueba en CI las convenciones verificables ni las variables de [Distribución](plataformas/transversal.md#distribución).

Una convención que puede verificarse automáticamente se agrega junto con lo que la verifica ([README.md](README.md#principios)).

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Carpetas de primer nivel | «server/» | El nombre de cada carpeta de primer nivel | [scripts/verificar.py](scripts/verificar.py) |
| Archivos del raíz | «`README.md`», «El estado va en una línea», «Lo propio del repositorio» | El `README.md` con su línea de estado, el `.gitignore` del raíz y el de `server/`, y `node_modules/` en el de cada carpeta con `package.json` | [scripts/verificar.py](scripts/verificar.py) |
| Archivos del raíz | «`.gitattributes`» | `.gitattributes` sin editar | [scripts/verificar.py](scripts/verificar.py) |
| Archivos del raíz | «`permissions`» | Lo que declara la versión, con cada línea de `permissions`, aceptado por `deploy.py` | [scripts/verificar.py](scripts/verificar.py) |
| Scripts de shell | «Un script de `sh`» | Un script de `sh` con `set -e` no niega con `!` | [scripts/verificar.py](scripts/verificar.py) |
| CI | «El workflow corre», «`ci.yml` lleva el job» | `ci.yml`, con su corrida semanal y el job `canone` | [scripts/verificar.py](scripts/verificar.py) |
| CI | «Cada job corre», «No hay valor», «Un repositorio» | El `runs-on` de cada job con su `RUNNER_<JOB>`; cada variable con uno de los seis valores, de macOS en un job que construye para iOS o macOS y del sistema en la matriz de escritorio; ninguna `RUNNER_` que no es de un job, y solo GitHub en un repositorio público | [scripts/verificar.py](scripts/verificar.py), con `--variables` en el job `canone` |
| CI | «Un job no usa», «Un paso que instala», «Un contenedor», «`actions/setup-python` corre» | `ci.yml` y `release.yml`, sin `services:`, con cada paso que usa `sudo` o `setup-python` y cada contenedor solo en GitHub | [scripts/verificar.py](scripts/verificar.py) |
| CI | «Un job no lleva `name:`» | Ningún job de `ci.yml` ni de `release.yml` lleva `name:` | [scripts/verificar.py](scripts/verificar.py) |
| CI | «Un job no usa» | `scripts/services.py` sin editar, con `server/` | [scripts/verificar.py](scripts/verificar.py) |
