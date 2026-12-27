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

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Proyecto | «`sudo sh setup.sh`» | Que `setup.sh` instale las versiones de [stack.md](../stack.md): uv, Caddy, el Flutter de Flet y el de las apps de Flutter, el JDK, Node, pnpm, Playwright, las herramientas de línea de comandos de Android, la API de `compileSdk` y PostgreSQL | [scripts/verificar.py](../scripts/verificar.py) `--canone` |
