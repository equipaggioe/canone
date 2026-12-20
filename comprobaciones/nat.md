# Comprobaciones de NAT

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Cuánto suma el HAProxy de TierHive frente a la conexión directa por IPv6 | De 5 a 10 ms por petición. Desde Infinitum, con 20 peticiones por camino, el primer byte por HTTPS fue de 321 ms por el HAProxy y de 314 ms directo, y la descarga de 10 MB varió entre 10 y 44 Mbit/s en los dos caminos, sin diferencia clara | Sin versión: es un servicio | Linux | 2026-12-10 | A mano |
| Un cliente solo con IPv6 llega a la máquina | La PC y un Android en el Wi-Fi de casa llegan. El mismo Android con datos de Telcel no tiene IPv6 (`test-ipv6.com` da 0/10) | Sin versión | Windows y Android | 2026-12-10 | A mano |
| Caddy obtiene el certificado por el proxy de TierHive, sin AAAA | Sí, con HTTP-01 y con TLS-ALPN-01, contra el Let's Encrypt de pruebas. El primer intento de HTTP-01 recibió 503, antes de que los chequeos del HAProxy dieran la máquina por viva, y Caddy reintentó solo | Caddy 2.11; Debian 13 | Linux | 2026-12-10 | A mano |
| Desde dónde llega el proxy de TierHive | Con dos regiones, Vint Hill y Beauharnois, desde `10.0.0.61` y `10.0.0.57`, cada una con chequeos `LOCAL` cada 2 s, y con la IPv4 pública del visitante en el encabezado PROXY | Sin versión: es un servicio | Linux | 2026-12-11 | A mano |
