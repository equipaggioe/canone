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
así que el camino por IPv4 hace falta. Lo comprobado está en `pendientes/maquina-detras-de-nat.md`.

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
  AAAA y dos claves de consola. Al pasar a producción, un AAAA olvidado deja a esos clientes en la
  máquina vieja.
- Un proxy que abre el TLS, o uno sin el encabezado PROXY: el primero le deja leer al proveedor
  las contraseñas y las sesiones, y el segundo esconde la dirección del visitante.
