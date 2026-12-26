# ADR-0172 · Una tarea que maneja Chromium corre en su instancia de `PRODUCTO-browser@`, con el Chromium de Debian

- **Estado:** Aceptada. Los puntos 4 y 5 son *(propuesta)*. El punto 3, y en el 5 quién escribe el calendario, los
  reemplaza el [ADR-0336](0336-lo-que-declara-una-version-viaja-en-su-release-y-lo-aplica-deploy-py.md)
- **Fecha:** 2026-11-17
- **Alcance:** [`plataformas/despliegue.md`](../plataformas/despliegue.md), «Máquina» y «Procesos»; [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Tareas»; [`stack.md`](../stack.md); `install.py`, `packages.py`, `PRODUCTO-browser@.service` y `PRODUCTO-browser@.timer` de `plantilla/infra/`

## Contexto

bot necesita una tarea periódica que abra un sitio en Chromium con Playwright y lea su captcha con
ddddocr. Lo que se probó el 2026-11-17 con Chromium, Playwright y ddddocr en una unidad como
`PRODUCTO-task@` está en [comprobaciones/despliegue.md](../comprobaciones/despliegue.md): el Node de Playwright
muere con `MemoryDenyWriteExecute=`, el filtro de llamadas mata a Chromium sin `setpriority`,
`pkey_alloc` y `capset`, la cuenta de `DynamicUser=` no le sirve, y en una unidad `oneshot` solo
`TimeoutStartSec=` corta la vuelta. `systemd-analyze security` da 1.2 a `PRODUCTO-task@` y 1.3 a la
unidad sin `MemoryDenyWriteExecute=` y con las tres llamadas.

## Decisión

1. **Una tarea que maneja Chromium corre en `PRODUCTO-browser@.service`**, una copia de
   `PRODUCTO-task@.service` sin `MemoryDenyWriteExecute=` y con `SystemCallFilter=setpriority`,
   `SystemCallFilter=pkey_alloc` y `SystemCallFilter=capset`, y la dispara
   `PRODUCTO-browser@.timer`. Las demás unidades no cambian.
2. **El Chromium es el de Debian 13, `chromium-headless-shell`**, que instala `packages.py
   --browser`. La tarea lo lanza con `executable_path="/usr/bin/chromium-headless-shell"`.
3. **`install.py --browser` falla sin `chromium-headless-shell`.**
4. *(propuesta)* **Una vuelta termina a la hora**, con `TimeoutStartSec=1h`.
5. *(propuesta)* **La app declara la tarea en `BROWSER_TIMERS` de `tasks.py`**, `{tarea:
   OnCalendar}`, como `TIMERS` del [ADR-0151](0151-una-tarea-con-otro-calendario-corre-en-su-instancia-de-task.md),
   y quien instala la pasa como `install.py --browser <tarea>=<OnCalendar>`, que escribe su
   calendario en `PRODUCTO-browser@<tarea>.timer.d/calendar.conf`. Una tarea va en un solo
   `--task` o `--browser`. `packages.py` recibe las mismas `--browser`.
6. **`scripts/infra/browser.sh` lo comprueba** en el job `install` de `infra.yml`, y `seccomp.sh`
   y el job `exposure` cubren la unidad nueva.

## Consecuencias

- Solo la tarea que lo pide pierde `MemoryDenyWriteExecute=`: el servidor, la purga, el barrido y
  las demás tareas siguen con él.
- Chromium corre sin su propio sandbox. Lo aísla la unidad, que no le deja crear espacios de
  nombres; el sandbox de Chromium los necesita.
- Chromium se actualiza con `unattended-upgrades`, y Debian 13 sube de versión mayor en sus
  actualizaciones de seguridad. Playwright solo garantiza el Chromium de su misma versión: una
  versión de Debian que rompa a Playwright la detecta `browser.sh` o la tarea en la máquina.
- La máquina carga unos 230 MB más con `chromium-headless-shell`.
- Una tarea que necesite más de una hora por vuelta no cabe en esta unidad.

## Descartado

- **Aflojar `PRODUCTO-task@`:** todas las tareas de todas las apps perderían
  `MemoryDenyWriteExecute=` y su filtro.
- **Un proceso permanente con su unidad:** un navegador colgado lo deja colgado, y la tarea
  periódica ya trabaja sobre lo que encuentra en la base.
- **El Chromium de Playwright, bajado en `release.yml` dentro del artefacto:** suma 101 MB
  comprimidos a cada versión, pide además `sched_setaffinity` y solo se actualiza al cambiar de
  versión de Playwright.
- **Bajarlo en `deploy.py`:** el navegador quedaría fuera del `.sha256` firmado.
- **`SystemCallErrorNumber=EPERM`:** una llamada negada fallaría en silencio, como dice el
  [ADR-0149](0149-las-unidades-de-la-app-permiten-mbind.md).
- **Sacar `@resources` o `@privileged` del filtro:** volverían todas sus llamadas, y Chromium usa
  una sola de cada grupo.
- **`RuntimeMaxSec=` como tope:** no corta una unidad `oneshot`.
