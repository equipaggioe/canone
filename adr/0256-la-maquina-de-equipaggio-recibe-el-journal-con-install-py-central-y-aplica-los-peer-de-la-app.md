# ADR-0256 · La máquina de Equipaggio recibe el journal con `install.py --central`, y un programa de root aplica los `[Peer]` que escribe la app

- **Estado:** Aceptada el 2026-11-19 por el desarrollador, en el plan de despliegue de equipaggio
  (P4): `install.py --central` instala el extremo de WireGuard en la interfaz `central`,
  `central.nft`, los drop-ins de `systemd-journal-remote` y una unidad de `root` que aplica los
  `[Peer]` con `wg syncconf`, y la app los escribe en `/var/lib/<app>/peers/`, donde `sweep` no
  borra. Los puntos marcados *(propuesta)* se eligieron al construirlo, sin preguntar.
- **Fecha:** 2026-11-29
- **Alcance:** [`plataformas/despliegue.md`](../plataformas/despliegue.md), «Registros»,
  «Firewall» y «Máquina»; `install.py`, `packages.py`, `uninstall.py`, `central.conf`,
  `central.nft`, los drop-ins del receptor, `peers` y `PRODUCTO-peers.*` de `plantilla/infra/`, y
  `scripts/infra/central.sh`, `nftables.sh` y `network.py`

## Contexto

El [ADR-0100](0100-los-registros-salen-a-equipaggio-el-journal-por-wireguard-y-event-log-por-una-ruta-de-salud.md)
saca el journal de cada máquina por un túnel de WireGuard hacia equipaggio, y Canone no instalaba
el otro extremo. La API de equipaggio escribía los `[Peer]` en su `StateDirectory=`, donde `sweep`
borra cada archivo de más de una hora que no es de una fila `_file`.

Comprobado el 2026-11-29 en un Debian 13 de `systemd-nspawn`, con [scripts/infra/central.sh](../scripts/infra/central.sh):
la interfaz sube con su llave, el receptor escucha en `10.77.0.1:19532`, los `[Peer]` que la
cuenta de la app escribe con un borrador y un cambio de nombre llegan a la interfaz, y el journal
de una máquina en otro namespace llega por el túnel, a través del firewall, al archivo de su
dirección.

## Decisión

1. `install.py --central` instala, en la máquina de equipaggio, `wg-quick@central` con
   `/etc/wireguard/central.conf`, `central.nft` y el receptor del journal. `packages.py --central`
   instala `wireguard-tools` y `systemd-journal-remote`.
2. La app escribe los `[Peer]` en `/var/lib/<app>/peers/`, que `sweep` no toca, y una unidad de
   `root` los aplica con `wg syncconf`.
3. *(propuesta)* La carpeta es la hermana del `StateDirectory=` del servidor, como `last-backup`,
   y el servidor la escribe con `ReadWritePaths=`: un segundo `StateDirectory=` haría de
   `$STATE_DIRECTORY` una lista, que `files.folder()` no lee.
4. *(propuesta)* El servicio corre `/usr/local/lib/<app>/peers`, que toma solo secciones
   `[Peer]` con una llave y una dirección `/32` del túnel, y falla con cualquier otra línea: la app
   no cambia la interfaz que corre como `root`.
5. *(propuesta)* `<app>-peers.path` vigila la carpeta, y `wg-quick@central` arranca el servicio
   cada vez que sube, porque `wg syncconf` no guarda los `[Peer]` en el archivo. El servicio va sin
   límite de arranques.
6. *(propuesta)* Una máquina que recibe no se reinstala sin `--central`, como una que envía sin
   `--logs`, y `--central` no va con `--logs`.

## Consecuencias

- Cada máquina que envía tiene la llave pública que imprime `install.py --central`: perder
  `central.conf` obliga a darles otra a todas.
- La app de equipaggio escribe en `/var/lib/<app>/peers/peers.conf`, y no en su `StateDirectory=`.
- La retención de `/var/log/journal/remote/` y el aviso de una máquina callada siguen en
  equipaggio.

## Descartado

- **Un segundo `StateDirectory=` para los `[Peer]`:** `$STATE_DIRECTORY` pasa a ser una lista
  separada por `:`.
- **Que la unidad pase el archivo de la app tal cual a `wg syncconf`:** la cuenta de la app podría
  cambiar la interfaz, su puerto o su llave.
- **Que `sweep` respete un nombre de archivo:** mezcla en la carpeta de los archivos algo que no es
  de una fila.
