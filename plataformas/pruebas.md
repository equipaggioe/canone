# Pruebas

La máquina donde el desarrollador y el asistente prueban en Linux lo que el CI prueba en GitHub: un Debian 13 con lo que piden las piezas de [stack.md](../stack.md).

## Proyecto

- La máquina es solo de pruebas: una distro de WSL en Windows y un contenedor de `systemd-nspawn` con Debian 13 en una PC con Linux, como la de los runners ([runner.md](runner.md)). Una prueba instala servicios, cambia `sysctl` y deja bases a medias, y en la máquina del desarrollador eso queda.
- `sudo sh setup.sh` prepara la máquina y se puede repetir: instala solo lo que falta. Es la única fuente de lo que tiene: lo que falta se agrega a `setup.sh`, no a mano, para que una máquina nueva quede igual.
- La máquina arranca con systemd y entra como root. En WSL, `setup.sh` lo escribe en `/etc/wsl.conf`, y quita el PATH de Windows: una prueba no corre por error un programa de Windows.
- PostgreSQL usa la cuenta `postgres` con la contraseña `postgres`, como el servicio de PostgreSQL del CI.
- Cada prueba trabaja en `/testing/<repositorio>-<tema>/` y la borra al terminar: dos pruebas no se pisan, y lo que queda no ocupa el disco.
- Una copia para restauración, la máquina recién preparada en un `tar.gz`, la devuelve a cero cuando una prueba la deja rota. Se vuelve a exportar después de cada cambio de `setup.sh`.

Plantilla: [plantilla/pruebas/](../plantilla/pruebas/), con `setup.sh`.

## Servidor de ejemplo

El servidor de un repositorio sobre sus datos de ejemplo, para lo que necesita uno de verdad fuera del CI: las pruebas de una app en un teléfono, las capturas de sus pantallas o probarla a mano.

- `python3 server.py <repositorio>` lo levanta en la máquina de pruebas, y lo borra al terminar. Es el único programa que lo hace: un script propio de un repositorio se separa de `Settings` y de los roles de producción sin que nadie lo note.
- En WSL la máquina ya ve la carpeta del repositorio. En el contenedor se monta con `machinectl bind --read-only`, junto con `plantilla/`, y se desmonta al terminar. El contenedor usa la red del equipo (`VirtualEthernet=no`), y el servidor se abre en `localhost` en los dos.
- Es desechable: una copia del servidor con sus cambios sin commit, y un PostgreSQL y un Valkey propios, de [`services.py`](../repositorio.md#ci). No usa la base con la que se trabaja ni pide la contraseña de su administrador.
- Corre como en producción: las migraciones, con el dueño del esquema, y los datos de ejemplo y el servidor, con el rol del servidor ([despliegue.md](despliegue.md#postgresql)).
- Sus credenciales son las de `server/sample.json` ([fastapi.md](fastapi.md#configuración)). `--credentials` lee de la entrada las que se reemplazan, una línea `campo=valor` por credencial hasta una vacía, como la cuenta de servicio de Firebase para mandar push de verdad.
- `POST /reset`, en el puerto de `--control`, lo devuelve a sus datos de ejemplo, recién escritos: lo que cambia una corrida, y lo que vence, como la última posición de alguien, no llega a la siguiente. Responde la cookie de la sesión de un superadministrador, que entra con una passkey que aquí no tiene nadie. Las demás cuentas entran como en la app, con el código de su teléfono en `review_codes`. El `domain` es `localhost:<puerto>`, el `Host` que mandan la app y quien la prueba: una passkey no se registra en él.
- Vive lo que vive su entrada: se detiene y se borra cuando quien lo lanzó la cierra o muere. No queda un servidor corriendo sin dueño.

Plantilla: [plantilla/pruebas/server.py](../plantilla/pruebas/server.py).

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «`sudo sh setup.sh`» | Que `setup.sh` instale las versiones de [stack.md](../stack.md): uv, Caddy, el Flutter de Flet y el de las apps de Flutter, el JDK, Node, pnpm, Playwright, las herramientas de línea de comandos de Android, la API de `compileSdk` y PostgreSQL | [scripts/verificar.py](../scripts/verificar.py) `--canone` |
| Servidor de ejemplo | «`python3 server.py <repositorio>`», «Corre como en producción», «`POST /reset`, en el puerto», «Vive lo que vive» | Que `server.py` levanta el servidor de la plantilla con los roles de producción, vuelve a sus datos con `POST /reset`, abre la sesión de un superadministrador y no deja nada al cerrarse su entrada | [scripts/infra/sample.sh](../scripts/infra/sample.sh) |
