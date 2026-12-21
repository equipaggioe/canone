# ADR-0315 · El firewall del proveedor deja entrar todo, y filtra solo el de la máquina

- **Estado:** Aceptada. El usuario la eligió (2026-12-21) en lugar del ADR-0314
- **Fecha:** 2026-12-21
- **Alcance:** [`despliegue.md`](../plataformas/despliegue.md), «Firewall»

## Contexto

El [ADR-0314](0314-el-firewall-del-proveedor-abre-los-mismos-puertos-que-el-de-la-maquina.md) pedía que el firewall del proveedor abriera los mismos puertos que el de la máquina. En la máquina de equipaggio, lo que escucha fuera del loopback es lo que «Firewall» ya abre a internet, el receptor del journal en la dirección del túnel, el cliente DHCP y LLMNR, que el [ADR-0313](0313-la-maquina-no-responde-llmnr-ni-mdns.md) apaga: medido con `ss -tulpn` el 2026-12-21. La base, Valkey y la app escuchan solo en el loopback o en un socket. Una segunda barrera solo corta algo si el firewall de la máquina no carga y además algo escucha afuera por error.

Lo que sí costó: el 25 que abrió `install.py --mail` no llegó durante 20 días porque faltaba en el firewall del proveedor, y desde la máquina no se veía por qué.

## Decisión

1. Si el proveedor filtra con un firewall propio, ese firewall deja entrar todo. Lo que entra lo decide solo el nftables de la máquina, que `install.py` configura.

## Consecuencias

- Un puerto que abre `install.py` llega sin otro paso, y un puerto cerrado se busca en un solo lugar.
- Si el nftables de la máquina no carga, queda expuesto lo que escucha fuera del loopback, sin otra barrera.

## Descartado

- **Los mismos puertos en los dos firewalls (ADR-0314):** dos barreras, pero cada puerto nuevo se abre también a mano en el del proveedor, y si falta no se ve desde la máquina.
