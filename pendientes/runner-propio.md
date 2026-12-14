# El CI en runners propios

Tema pendiente: **en construcción**. El 2026-12-12 el usuario eligió correr el CI y los releases de
los repositorios privados en runners propios, para no depender de los minutos que GitHub da gratis,
y que cada job se pueda mover entre GitHub y una máquina propia desde Consola.

Lo construido ya está en su documento: [runner.md](../plataformas/runner.md), «CI» de
[repositorio.md](../repositorio.md#ci) y el bloque «Runner» de [stack.md](../stack.md). Aquí queda
solo lo que falta y lo que no tiene otro lugar.

## Lo que falta

| Qué | Estado (2026-12-13) |
| :--- | :--- |
| El VPS del runner de Linux | TierHive, Dallas, Debian 13, SSH en `167.17.67.90:7511` con la llave `~/.ssh/vps_runners`: su SSH no deja entrar a root con contraseña (`permitrootlogin without-password`). Tiene 2 núcleos (Xeon E5-2650L v4), 2 GB y 20 GB, por debajo del mínimo de «Decidido». El 2026-12-14, `runner.py install --jobs 1` tardó 6 min, creó la swap de 4 GB y dejó 11 GB libres; con dos repositorios privados de prueba, ya borrados, los dos jobs lanzados juntos corrieron uno después del otro, con Node de la caché compartida, y sus carpetas quedaron vacías. La base quedó instalada, sin runners |
| Registrar los repositorios privados en el VPS | Sin hacer. Al conectarse, corren los jobs de Linux que esperan en la cola (presenze y cadenza tienen uno). Se pregunta antes |
| percorso | La fase 9 está en `main` desde el 2026-12-12 sin CI ni `v0.1.6`: espera al VPS |
| Qué repositorios van en el VPS | El usuario trabaja con unos 4 a la vez, y quiere poner y quitar del VPS los que use; los demás, en GitHub. Con 4 sin Android ni Flutter alcanza el VPS actual (estimado, 6 a 9 GB y 2 GB con la swap); con Flutter o Android, hace falta subirlo a 4 GB y unos 40 GB. Hoy los 9 privados tienen Linux en el runner propio |
| GitHub en los privados | Desde el 2026-12-12 no corre sus jobs: la cuenta no tiene tarjeta. Comprobar si vuelve con el cupo del mes. Si no, un repositorio que se saca del VPS queda sin CI |
| servizio | Su job `canone` ya corre `verificar.py --variables` (2026-12-14), y falla por lo que servizio ya no cumplía (157 incumplimientos), entre ellos sus `RELEASE_DESKTOP_LINUX`, `_MACOS` y `_WINDOWS`, que no existen |
| La corrida semanal del lunes | Medir el primer lunes en el VPS si satura la máquina; si satura, cada repositorio pasa a una hora distinta |
| Los botones de runners de Consola | Al usuario no le gustaron varios detalles de «Instalar runner», «Quitar runner», «Runners de esta PC» y «Dónde corre». Se revisan y corrigen después de cerrar los pendientes actuales. Entre ellos: poner o quitar un repositorio del VPS lleva dos pasos, «Instalar runner» o «Quitar runner» en la máquina y «Dónde corre» en el repositorio, y si se hace solo el primero, los jobs quedan en la cola (al quitarlo) o siguen en GitHub (al ponerlo) |
| El runner de Windows se actualiza solo | Sin comprobar: al pasar a la 2.339.0 podría heredar el error que no crea el servicio ([actions/runner#4929](https://github.com/actions/runner/issues/4929)) |

### Propuestas abiertas

| Propuesta | Por qué |
| :--- | :--- |
| Quitar la limpieza semanal de `runner.ps1`, y dejarla en `runner.py` | El usuario instala el runner de Windows cuando lo usa y lo borra después, y al borrarlo se va su caché. Hoy Consola no lo usa así: «Instalar runner» lo deja instalado y «Runners de esta PC» lo arranca y lo detiene. En el VPS el runner queda siempre prendido, y ahí la limpieza hace falta |

### Por verificar

- Cuánto espera en la cola un job sin runner conectado (se lee 24 horas).
- El cobro de 0.002 US$ por minuto a los runners propios en privados, anunciado para marzo de 2026 y
  postergado: con este volumen serían ~8.6 US$/mes.
- La velocidad contra GitHub.

## Decidido

| Qué | Decisión |
| :--- | :--- |
| Reparto inicial | Las tareas de Linux, en un runner propio. Las de Windows y macOS, en GitHub: con Linux fuera usan ~1,400 de los 2,000 minutos. consola, que es público, todo en GitHub |
| Primera máquina | Un VPS para el runner de Linux, con Debian 13 |
| El VPS | Con `--jobs 1`, 2 núcleos, 4 GB y 50 GB; con `--jobs 2`, 8 GB, porque dos builds de Gradle juntos usan 6 a 8. Estimado, sin medir: la base, 4 GB; los 10 runners, 2.5 (246 MB cada uno, medido en Windows); la caché de herramientas, 4; las de uv, pnpm, Gradle, pub y Chromium, 8 a 12; la carpeta del job, 1 a 3; el SDK de Android, 3 |
| Windows cuando se acaba el cupo | Sus tareas pasan a un runner propio de Windows |
| Sin organización | La cuenta es personal, y cada repositorio tiene su runner en cada máquina |
| La corrida semanal de `ci.yml` | Se queda: el OWASP Top 10 pide vigilar sin pausa las vulnerabilidades de los componentes ([A03:2025](https://top10.owasp.org/2025/A03_2025-Software_Supply_Chain_Failures)), y sin ella un repositorio sin commits no se vuelve a auditar |

## Contexto (verificado 2026-12-12)

| Qué | Estado |
| :--- | :--- |
| Bloqueo | Desde el 2026-12-12 GitHub no arranca los jobs de sus máquinas en los privados: «recent account payments have failed or your spending limit needs to be increased». La cuenta no tiene tarjeta. Los jobs en runners propios sí corren |
| Cupo | 2,000 minutos al mes para todos los privados juntos; un minuto de Windows cuenta doble y uno de macOS, diez. Los públicos no gastan |
| TierHive | En la prueba del 2026-12-10, el proveedor estaba en alfa, sin SLA ni API, y la VPS quedó inactiva una vez sin aviso. Si se cae, sus tareas pasan a GitHub desde Consola |

Consumo, con la duración de cada job redondeada al minuto (`gh api .../actions/runs/{id}/jobs`):

| Mes | Linux | Windows | macOS | Cupo usado |
| :--- | ---: | ---: | ---: | ---: |
| Octubre | 183 | 23 | 12 | 349 |
| Noviembre | 957 | 82 | 0 | 1,121 |
| Diciembre, del 1 al 12 | 1,658 | 272 | 0 | 2,202 |
| Diciembre, proyectado a 31 días | ~4,280 | ~700 | 0 | ~5,680 |

Al ritmo de diciembre, todo en GitHub pagando el excedente costaría ~21 US$/mes; con Linux en un
runner propio, Windows y macOS caben en el cupo y solo se paga la máquina.
