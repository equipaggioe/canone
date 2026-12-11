# ADR-0293 · Una máquina detrás de NAT se instala con `--proxy`, en una página aparte y sin IPv6

- **Estado:** Aceptada el 2026-12-10 por el desarrollador
- **Fecha:** 2026-12-10
- **Alcance:** `nat.md`, `despliegue.md`, `install.py`, `uninstall.py`, el `Caddyfile` y `infra.yml`

## Contexto

Canone suponía una máquina con IPv4 propia. Una VPS NAT de TierHive cuesta unos USD 1,5 al mes:
comparte la IPv4 del proveedor, reenvía un puerto TCP al 22, y su HAProxy en modo TCP pasa el 80
y el 443 sin abrir el TLS, con un encabezado PROXY v2 que trae la dirección del visitante. El
2026-12-10, desde México, el camino por el HAProxy sumó de 5 a 10 ms por petición frente a la
conexión directa por IPv6, y la descarga no mostró diferencia. Los datos de Telcel no dan IPv6,
así que el camino por IPv4 hace falta.

Lo comprobado en la VPS de TierHive (Debian 13.7, Caddy 2.11.9):

| Prueba | Resultado |
| :--- | :--- |
| Rendimiento, 2026-12-10, desde Infinitum (México), 20 peticiones por camino | Primer byte por HTTPS: 321 ms por el HAProxy y 314 ms directo por IPv6. La descarga de 10 MB varió entre 10 y 44 Mbit/s en los dos caminos, sin diferencia clara |
| Clientes solo con IPv6, 2026-12-10 | La PC y un Android en el Wi-Fi de casa llegan; el mismo Android con datos de Telcel no tiene IPv6 (`test-ipv6.com` da 0/10) |
| ACME por el proxy, sin AAAA, 2026-12-10, contra Let's Encrypt de pruebas | Emitido con HTTP-01 y con TLS-ALPN-01. El primer intento de HTTP-01 recibió 503, antes de que los chequeos del HAProxy dieran la máquina por viva, y Caddy reintentó solo |
| «Configurar VPS» completo con percorso, 2026-12-11 | Pasó, con el certificado de producción. Con dos regiones, Vint Hill y Beauharnois, el proxy llegó desde `10.0.0.61` y `10.0.0.57`, cada una con chequeos `LOCAL` cada 2 s; `proxies.py` encontró las dos y la app respondió por las dos, con la IPv4 pública del visitante en su registro |
| Lo que agrega el proveedor | La [Acceptable Use Policy](https://tierhive.com/acceptable-use.php) del 2026-04-01 dice que TierHive está en alfa, pide no usarlo en producción y no da SLA. No tiene API: cada host del proxy y su TXT de validación se hacen a mano. La VPS de prueba quedó inactiva una vez, sin aviso |

De los caminos por IPv4 sin IPv4 propia, el proxy TCP con PROXY protocol es el único que no abre
el TLS y entrega la dirección del visitante. Un proxy por SNI sin el encabezado la esconde; uno
HTTP, o el proxy y el túnel de Cloudflare, abren el TLS; y los puertos reenviados no dan el 80 ni
el 443. En los foros de VPS NAT revisados no apareció otro proveedor con un proxy así.

## Decisión

1. Lo que cambia detrás de NAT va en una página propia, `nat.md`, hija de `despliegue.md`, que
   lee solo una máquina sin IPv4 propia. Fuera de ella, cada línea que la toca la nombra:
   `grep -rn "nat.md"` las encuentra.
2. `install.py --proxy <dirección>` escribe `/etc/caddy/nat/proxy.caddy`, que el `Caddyfile`
   importa: `proxy_protocol` solo desde esa dirección, con `fallback_policy reject`, y el sitio
   `http://` que lleva a HTTPS con 308.
3. La máquina no usa IPv6, aunque el proveedor la dé.
4. `nat.md` dice con qué no se usa `--proxy`, y `install.py` no lo impide.

## Consecuencias

- Dejarlo es borrar `nat.md`, `proxy.caddy` y `scripts/infra/proxy.sh`, y quitar las líneas que
  nombran `nat.md`.
- Sin AAAA, Let's Encrypt valida solo por el proxy. Ese camino no se probó, y `nat.md` queda en
  desarrollo hasta probarlo.
- Una app con llamadas no va detrás de NAT: TURN no tiene por dónde entrar.
- La redirección a HTTPS es la del sitio `http://`: la que Caddy crea sola lee el encabezado
  PROXY como la petición y responde 400.

## Descartado

- Una sección en `despliegue.md`: mezclaba lo optativo con lo que rige para toda máquina, y
  dejarlo pedía buscar las líneas una por una.
- IPv6 junto al proxy: daba HTTP/3 y TURN solo a los clientes con IPv6, y pedía `ipv6.py`, el
  AAAA y dos claves de consola. Al cambiar de máquina, un AAAA olvidado deja a esos clientes en la
  máquina vieja.
- Un proxy que abre el TLS, o uno sin el encabezado PROXY: el primero le deja leer al proveedor
  las contraseñas y las sesiones, y el segundo esconde la dirección del visitante.
