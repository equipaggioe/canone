# ADR-0336 · Lo que declara una versión viaja en su release, y lo aplica `deploy.py`

- **Estado:** Aceptada el 2026-12-26 por el desarrollador, a partir de su resumen: cada versión lleva lo que
  declara, desplegarla lo aplica, y volver a la anterior lo devuelve. Los detalles técnicos los dejó a lo
  recomendado.
- **Fecha:** 2026-12-26
- **Alcance:** «Caddy», «Máquina», «Procesos» y «Versiones» de
  [`plataformas/despliegue.md`](../plataformas/despliegue.md); «Tareas» de
  [`plataformas/fastapi.md`](../plataformas/fastapi.md); `permissions` en
  [`repositorio.md`](../repositorio.md); `install.py` y `deploy.py` de `plantilla/infra/`; `release.yml` y
  `ci.yml` de la plantilla; quien despliega, como Consola

## Contexto

El código de cada versión declara cosas que la máquina tiene que aplicar: sus tareas y su calendario, sus
workers, su subida más grande, las funciones del navegador que usa y las piezas que publica. Hoy las aplica
`install.py`, con argumentos que quien despliega lee del repositorio. `deploy.py`, que cambia la versión, no
las toca. De ahí salen tres problemas:

- **Una declaración nueva no hace nada hasta volver a correr `install.py`, y nada lo avisa.** Pasó en banditore
  en 2026-12 con una tarea nueva de `TIMERS`.
- **La máquina puede quedar con lo declarado en otra versión.** Los argumentos salen de la copia del repositorio
  de quien despliega, no del tag desplegado, y volver a una versión anterior no los devuelve.
- **`deploy.py` lleva escritos los workers, las piezas en Java y los instalables de la última corrida de
  `install.py`.** Una versión que agrega o quita uno se despliega con la lista anterior. Leído en el código, sin
  probar.

El 2026-12-26, los diez repositorios con `server/` y `release.yml` tienen `permissions`, ocho declaran tareas en
`TIMERS`, dos en `WORKERS`, uno en `BROWSER_TIMERS` y uno `UPLOAD_MB`.

[The Twelve-Factor App, «Build, release, run»](https://12factor.net/build-release-run), pide que una versión no
cambie después de creada y que se pueda volver a la anterior. El
[`Procfile` de Heroku](https://devcenter.heroku.com/articles/procfile) declara los procesos en el código de la
app.

El [ADR-0136](0136-el-repositorio-declara-sus-permisos-del-navegador-en-permissions.md) descartó llevar
`permissions` en el release, porque pedía tocar `release.yml`, `deploy.py`, Caddy y la vuelta atrás para una lista
que cambia poco. Esa lista sigue cambiando poco. Lo que cambia es que el mismo mecanismo sirve ahora para todo lo
que declara una versión, y las tareas sí cambian.

## Decisión

1. **Lo que es igual en todo despliegue de una versión es de la versión, y lo demás es de la máquina.** Lo de la
   máquina lo aplica `install.py`, y lo de la versión, `deploy.py`:

   | Argumento de hoy | De quién es | Por qué |
   | :--- | :--- | :--- |
   | `<app>`, `<dominio>`, `<memoria>`, `--owner`, `--private` | Máquina | Identidad y tamaño de la máquina, y de dónde baja las versiones |
   | `--admin`, `--key`, `--signer` | Máquina | Quién entra y quién firma: una versión no puede darse ese permiso |
   | `--development` | Máquina | Deja vaciar la base: una versión no puede decidirlo |
   | `--extension` | Máquina | Pide un paquete y el superusuario de PostgreSQL |
   | `--turn`, `--turn-ip`, `--mail`, `--mail-domain`, `--central`, `--logs*`, `--proxy` | Máquina | Paquetes, secretos, puertos y direcciones |
   | `--without landing` | Máquina | Con la landing van GoatCounter, su cuenta y su usuario |
   | `--task`, `--worker` | Versión | Nombran tareas de su código |
   | `--browser`, `--java` | Versión, y su paquete, de la máquina | Nombran código suyo que necesita Chromium o el JRE |
   | `--allow`, `--upload` | Versión | Salen de `permissions` y de `UPLOAD_MB` |
   | `--pwa`, `--desktop`, `--mobile` | Versión | Nombran lo que trae su release |
   | `--without web`, `panel` o `sweep` | Versión | Dicen qué piezas y tareas trae |

2. **El artefacto lleva en su raíz `release.json`, con lo que declara la versión.** Lo escribe `scripts/release.py`,
   de Canone, en `release.yml`, a partir de `tasks.py`, `config.py`, `permissions`, las piezas y las variables
   `RELEASE_*`. `verificar.py` corre lo mismo en `ci.yml`: una declaración inválida falla antes de crear el tag. El
   archivo queda cubierto por el `.sha256` firmado, como el resto del artefacto.
3. **`release.json` lleva solo datos: nombres, calendarios, rutas y números.** `deploy.py` comprueba cada uno con
   las reglas que hoy aplica `install.py`, y falla con un campo que no conoce o un valor con saltos de línea.
4. **Las unidades siguen saliendo solo de Canone.** `install.py` instala siempre las plantillas
   `<app>-task@`, `<app>-browser@`, `<app>-worker@` y `<app>-java@`, que no corren sin una instancia. `deploy.py`
   solo habilita y deshabilita instancias, y escribe su calendario.
5. **`deploy.py` comprueba antes de cambiar nada.** Si la versión pide Chromium, el JRE o una landing que la
   máquina no tiene, falla, deja activa la anterior y dice qué correr.
6. **`deploy.py` aplica `release.json` al activar la versión**, antes de reiniciar las unidades y comprobar la
   salud. Recarga Caddy solo si cambió un sitio. Si Caddy no acepta los sitios nuevos, vuelven los que estaban, y
   la versión cuenta como una que no respondió.
7. **Donde `current` vuelve a la versión anterior, vuelve también lo que ella declara**, sea porque la nueva no
   respondió o porque se volvió atrás. Una versión que migró y no respondió sigue activa, con lo suyo.
8. **El código que aplica `release.json` está solo en `deploy.py`.** `install.py` termina llamando a
   `<app>-deploy --apply`, que vuelve a aplicar lo de la versión activa. Sin una versión activa, el dominio
   responde 404 hasta el primer despliegue.
9. **`install.py` pierde los argumentos que pasan a la versión**, y `packages.py` conserva los suyos.

## Consecuencias

- Una tarea nueva corre con la versión que la trae, también al desplegar por `ssh` sin otra herramienta.
- `install.py` se vuelve a correr solo por un cambio de la máquina o de la plantilla.
- Consola deja de leer del repositorio lo que pasa a la versión, salvo lo que necesita `packages.py`.
- `deploy.py` escribe como root en `/etc/caddy/sites/` y en `/etc/systemd/system/`, que hoy no toca. Un error suyo
  puede dejar Caddy sin arrancar: por eso devuelve los sitios que Caddy no acepta.
- Cada máquina pide una última corrida de `install.py`, después de desplegar una versión con `release.json`: sin
  ella, `install.py` falla sin cambiar nada.
- `deploy.sh`, `install.sh`, `browser.sh`, `java.sh` y `caddy.sh` cambian. `deploy.sh` suma cuatro casos: una
  versión que agrega una tarea y un worker, una que los quita, la vuelta atrás de cada una y una que pide un
  paquete que falta.
- Los ADR 0136, 0147, 0151, 0172, 0251, 0257, 0263, 0266 y 0331 anotan en su estado qué punto reemplaza este.

## Descartado

- **Que `deploy.py` aplique solo las tareas:** la subida, `permissions` y las piezas siguen con el mismo problema,
  y las unidades quedan con dos programas que las habilitan.
- **Que quien despliega compare lo declarado y vuelva a correr `install.py`:** depende de una herramienta, aplica
  el cambio después de activar la versión y no lo devuelve al volver atrás.
- **Correr `install.py` completo en cada despliegue:** reinicia GoatCounter, coturn y Postfix, y pide en cada
  despliegue los argumentos de la máquina.
- **Que el release lleve unidades de systemd o sitios de Caddy escritos por el repositorio:** Canone fija las
  unidades y su aislamiento, y una del repositorio podría bajarlo.
- **Que `deploy.py` instale los paquetes que faltan:** un despliegue pasaría a depender de `apt`, y volver atrás no
  los quita.
- **Pasar la ruta de la landing a la versión y dejar en `install.py` un argumento solo para las estadísticas:** la
  landing arrastra GoatCounter, y una pieza se agrega una vez en la vida del producto.
- **Que `deploy.py` lea `tasks.py` y `config.py` del artefacto, sin `release.json`:** el error aparecería en la
  máquina y no en CI, y `deploy.py` dependería de cómo se escribe el código de la app.
