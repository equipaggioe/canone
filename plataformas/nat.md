# Máquina detrás de NAT

Una máquina sin IPv4 propia: comparte la del proveedor, que le reenvía el SSH por un puerto y la web por un proxy. Hereda [despliegue.md](despliegue.md) y escribe solo lo que cambia detrás de NAT. Una máquina con IPv4 propia no la lee.

Plantilla: `proxy.caddy` de [plantilla/infra/](../plantilla/infra/), que instala `install.py --proxy`, y `proxies.py`, que encuentra la dirección de cada `--proxy`.

## Proveedor

- La máquina va detrás de NAT solo si el proveedor da un proxy TCP en el 80 y el 443 de su IPv4, que no abre el TLS y pone delante de cada conexión un encabezado PROXY con la dirección del visitante. Un proxy que abre el TLS le deja leer al proveedor las contraseñas y las sesiones, y sin el encabezado la app ve la dirección del proxy en vez de la del visitante: el límite de intentos y el registro de accesos dejan de distinguir a los visitantes. [The PROXY protocol](https://www.haproxy.org/download/2.9/doc/proxy-protocol.txt)
- El proveedor reenvía un puerto TCP de su IPv4 al 22 de la máquina, para el SSH.
- La máquina es una KVM: en un contenedor LXC u OpenVZ, nftables y el túnel de «Registros» no se probaron.
- La máquina no usa IPv6, aunque el proveedor la dé: el camino por el proxy hace falta igual, porque hay redes móviles que dan solo IPv4, y rinde lo mismo. El dominio lleva solo el registro A, hacia la IPv4 del proxy.

## Caddy

- `install.py --proxy <dirección>` escribe `/etc/caddy/nat/proxy.caddy`, que importa el `Caddyfile`: Caddy lee el encabezado PROXY con `proxy_protocol`, solo desde esa dirección, y corta la conexión que lo trae desde otra, con `fallback_policy reject`. Sin `--proxy`, `install.py` lo borra. [Caddy 2.11.9](https://raw.githubusercontent.com/caddyserver/caddy/v2.11.9/modules/caddyhttp/proxyprotocol/listenerwrapper.go)
- `--proxy` va una vez por cada dirección desde la que llega un proxy, como la de cada región del proveedor. Lleva la dirección, no la red del proveedor: desde otra máquina de esa red se podría falsificar la dirección del visitante.
- La dirección de cada `--proxy` la da `proxies.py`, no el panel del proveedor, que puede no mostrarla: durante unos segundos, anota la dirección de cada conexión al 80 o al 443 que abre con un encabezado PROXY. El proxy revisa la máquina cada pocos segundos con un encabezado `LOCAL`, sin que nadie la visite, y cada región desde su propia dirección, así que basta con que el host del proxy exista y apunte a la máquina. Con el 443 libre, antes de `install.py`, escucha ahí; con Caddy en el 443, lee los paquetes que llegan, y Caddy sigue sirviendo. Las direcciones que da reemplazan las de `--proxy`: una región nueva entra y una quitada sale.
- La redirección a HTTPS es el sitio `http://` de `proxy.caddy`, con 308: la que Caddy crea sola no recibe `listener_wrappers`, lee el encabezado PROXY como si fuera la petición y responde 400.
- El servidor recibe la dirección del visitante en `X-Forwarded-For`, como sin NAT: la app no cambia.
- Caddy obtiene el certificado por ACME, con HTTP-01 o TLS-ALPN-01: el proxy pasa el 80 como HTTP y el 443 sin abrir.

## Servicios

- `--proxy` no se usa con `--turn`, `--mail` ni `--central`: coturn pide el 3478 y su rango de relevo por UDP, Postfix el 25 y el extremo del registro central el 51820 por UDP, y el NAT reenvía a lo sumo un puerto de cada tipo. Una app con llamadas va en una máquina con IPv4 propia.
- El firewall no cambia: el proxy entra por el 80 y el 443.

## SSH

- `sshd` escucha en el 22, y quien entra usa el puerto que el proveedor reenvía.
- La receptora nombra ese puerto en su `~/.ssh/config`, con un `Host` del servidor: `backup.sh` y `backup.ps1` no cambian.

## Paso a una máquina con IPv4 propia

- La máquina nueva se instala sin `--proxy`, con lo que pide [despliegue.md](despliegue.md), y el registro A del dominio pasa a su IPv4.
- La receptora quita el puerto de su `~/.ssh/config`.
- En el proveedor se borran los hosts del proxy y lo que pidió para validarlos, como el TXT `_tierhive-validation.<host>` de TierHive.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Caddy | «`install.py --proxy <dirección>`», «La dirección», «La redirección», «El servidor recibe» | Que con el `proxy.caddy` de `install.py --proxy` la dirección del encabezado PROXY v2 llega al servidor en `X-Forwarded-For` solo desde la dirección de `--proxy`; que el 80 lleva a HTTPS con 308; que se acepta el encabezado `LOCAL` de los chequeos de salud; que se corta la conexión con un encabezado desde otra dirección, por HTTP y por HTTPS; que una conexión sin encabezado se sirve con su propia dirección, que sin `--proxy` `install.py` borra `proxy.caddy`, y que `proxies.py` da cada dirección que abre con un encabezado PROXY y no otra, con el 443 libre y con Caddy en él | El `Caddyfile` y el sitio de la app en el Caddy de su repositorio, en Debian 13, con [scripts/infra/proxy.sh](../scripts/infra/proxy.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
