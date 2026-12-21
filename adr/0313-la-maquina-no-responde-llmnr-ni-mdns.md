# ADR-0313 · La máquina no responde LLMNR ni mDNS

- **Estado:** Aceptada el 2026-12-21 por el desarrollador: si las máquinas no usan LLMNR ni mDNS,
  Canone los apaga. Los puntos marcados *(propuesta)* se eligieron al construirlo.
- **Fecha:** 2026-12-21
- **Alcance:** [`despliegue.md`](../plataformas/despliegue.md), «Firewall»; `resolved.conf`,
  `install.py` y `uninstall.py` de `plantilla/infra/`, y `scripts/infra/install.sh`

## Contexto

La barra de estado de Consola, que lista lo que escucha en un VPS, mostró el 5355 abierto en tres
de cuatro VPS con Debian 13: es el LLMNR de systemd-resolved, que de fábrica escucha en todas las
interfaces. En uno, además, el 5353 de mDNS, de un avahi-daemon que trajo la imagen del proveedor.
El firewall los descarta, pero escuchan: sin el firewall, o con una regla de más, quedan abiertos
([comprobaciones/despliegue.md](../comprobaciones/despliegue.md)).

Una máquina de Canone no resuelve nombres de su red local ni se anuncia en ella: habla con
dominios públicos por DNS.

## Decisión

1. `install.py` escribe `/etc/systemd/resolved.conf.d/00-<app>.conf` con `LLMNR=no` y
   `MulticastDNS=no`.
2. *(propuesta)* Reinicia systemd-resolved solo si corre (`systemctl try-restart`): una máquina
   sin él no lo necesita.
3. *(propuesta)* Si avahi-daemon está instalado, lo deshabilita y lo detiene, con su socket. No lo
   desinstala: el paquete es de la imagen, no de Canone.
4. *(propuesta)* `uninstall.py` borra el archivo y reinicia systemd-resolved si corre; no vuelve a
   habilitar avahi-daemon.

## Consecuencias

- Lo que escucha fuera del loopback es solo lo que deja entrar el firewall.
- La máquina no resuelve nombres `.local` ni de una sola etiqueta de su red.

## Descartado

- **Dejarlos, porque el firewall los descarta:** el firewall es una capa; lo que no hace falta no
  escucha.
- **Desinstalar avahi-daemon:** `install.py` no quita paquetes de la imagen.
