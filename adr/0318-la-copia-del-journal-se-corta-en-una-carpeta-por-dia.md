# ADR-0318 · La copia del journal se corta en una carpeta por día

- **Estado:** Aceptada el 2026-12-22. El usuario delegó la decisión: la opción recomendada en
  `registro_central.md` de equipaggio, sección 4, se aceptaba si al revaluarla seguía siendo la
  más conveniente y coherente con Canone. Se revaluó y se mantuvo.
- **Fecha:** 2026-12-22
- **Alcance:** [`plataformas/despliegue.md`](../plataformas/despliegue.md), «Registros»;
  `install.py`, `journal-days` y `PRODUCTO-journal-days.*` de `plantilla/infra/`

## Contexto

La máquina de Equipaggio guarda la copia del journal de las demás
([ADR-0256](0256-la-maquina-de-equipaggio-recibe-el-journal-con-install-py-central-y-aplica-los-peer-de-la-app.md)),
y la copia dura 365 días, como el journal de cada máquina, que también guarda direcciones IP de
personas. `systemd-journal-remote` solo limita por tamaño, escribe el mismo archivo de cada máquina
mientras ella sigue enviando y no lo cambia al reiniciarse, y `journalctl --vacuum-time=` solo
borra archivos archivados: un timer con `--vacuum-time=365d` nunca borraría nada (verificado el
2026-10-28 con systemd 257).

## Decisión

1. Cada día a las 00:00 UTC, un timer para el receptor y su socket, mueve
   `/var/log/journal/remote/` a `/var/log/journal/remote-days/<fecha UTC del corte>/` y arranca de
   nuevo el socket. El receptor crea la carpeta otra vez con la siguiente máquina que envía.
2. Después borra cada carpeta cortada hace 365 días o más: su entrada más nueva ya tiene 365 días.
3. Un segundo corte el mismo día no hace nada, y una carpeta que no se llama como una fecha se
   queda.

## Consecuencias

- Se borra por día, como `MaxRetentionSec=365day` con `MaxFileSec=1day` en cada máquina, sin
  importar cuánto envía cada una.
- El receptor está parado unos segundos al día; los uploaders reintentan sin límite
  (`StartLimitIntervalSec=0`).
- Una entrada que llega tarde, de una máquina que estuvo días sin enviar, queda en la carpeta del
  día en que llegó, y dura hasta 365 días desde entonces.
- Quien lee la copia entera recorre las carpetas: `journalctl --directory=` en cada una, o
  `--file=` con un patrón.

## Descartado

- **`MaxFileSize=` en `journal-remote.conf` y `--vacuum-time=365d`:** un archivo abarca lo que tarde
  en llenarse, distinto en cada máquina, y la retención se corre con él.
- **Reiniciar el receptor cada día:** no abre un archivo nuevo, sigue escribiendo en el mismo.
