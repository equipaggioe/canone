# Una máquina detrás de NAT

Tema pendiente: **decidido y construido en Canone, en desarrollo** ([ADR-0293](../adr/0293-una-maquina-detras-de-nat-se-instala-con-proxy-en-una-pagina-aparte-y-sin-ipv6.md)).
Rige [plataformas/nat.md](../plataformas/nat.md). Este archivo guarda lo comprobado y lo que falta;
se borra cuando `nat.md` deja de estar en desarrollo y consola está hecha.

## Estado (verificado 2026-12-10)

| Pieza | Estado |
| :--- | :--- |
| `plataformas/nat.md` | Escrita, con la nota «En desarrollo» |
| `install.py --proxy`, `proxy.caddy`, el `import` del `Caddyfile` y `uninstall.py` | Construidos |
| `scripts/infra/proxy.sh` y el job `proxy` de `infra.yml` | Construidos. Pasan en la distro `Testing`, con Caddy 2.11.9, y fallan sin `fallback_policy reject` o sin el sitio `http://` |
| IPv6 | Descartada (ADR-0293): no hay `ipv6.py`, ni AAAA, ni `VPS_IPV6`. Lo que sigue sobre IPv6 en este archivo es lo que se probó antes de descartarla |
| ACME por el proxy, sin AAAA | **Sin probar.** Pide un host de prueba en el panel de TierHive, en modo TCP, con su TXT, y un registro A sin proxy de Cloudflare hacia `158.69.255.89`. Cuando pase, se quita la nota de `nat.md` |
| consola | Sin hacer: `VPS_SSH_PORT` y `VPS_PROXY` de «Cómo lo maneja consola», sin las claves de IPv6 |
| `plantilla/receiver/backup.sh` y `backup.ps1` | Sin cambio: el puerto va en el `~/.ssh/config` de la receptora |

## Qué es una VPS NAT de TierHive

| Recurso | Qué da |
| :--- | :--- |
| IPv4 | Compartida (`158.69.255.89` en Beauharnois), con un TCP y un UDP reenviados por VPS. En la de prueba son `7511→22` y `7511→7511` |
| Red privada | Una `/24` por cliente (`10.19.47.0/24`) |
| IPv6 | Una `/64` por ubicación, gratis, y una dirección `/128` por VPS |
| Web por IPv4 | Su HAProxy, en el 80 y el 443 de la IP compartida, con dos modos (abajo) |
| Máquina | KVM, Debian 13.7 con kernel `cloud`, systemd, cloud-init, Python 3.13.5 |
| Plan probado | 1 vCPU, 2 GB, 10 GB NVMe, IOPS «Low», sin swap, unos USD 1,5 al mes |
| Reglas de uso | «DO NOT use TierHive for production workloads, critical data». Sin SLA |

El HAProxy tiene dos modos por dominio:

| Modo | Qué hace |
| :--- | :--- |
| HTTP | Abre el TLS con su propio certificado y reenvía HTTP por su red |
| TCP | Reenvía el 443 sin abrir el TLS y el 80 tal cual, a los puertos que se elijan, con un encabezado PROXY protocol v2 al frente de cada conexión. Acepta comodines. El panel lo marca como experimental y disponible en pocas regiones |

Cada dominio pide un TXT `_tierhive-validation.<host>` antes de quedar activo, y su registro A
apunta a la IP de cada región elegida.

## Hallazgos comprobados

Las pruebas se hicieron desde una PC con IPv4 e IPv6, contra la VPS de prueba.

### Red

| Prueba | Resultado |
| :--- | :--- |
| Entrada por IPv6, TCP 22, 80, 443, 3478 y 50000, y UDP 3478 | Todo llega, sin NAT ni filtro: funciona como una IP propia |
| Configuración de la IPv6 | No viene configurada: el netplan de cloud-init trae solo la IPv4. Un archivo aparte, `/etc/netplan/60-ipv6.yaml`, con la dirección y la ruta `::/0` hacia la puerta de enlace, la deja fija: sobrevive a un reinicio y cloud-init no lo toca |
| Salida por IPv4 | Sale por `158.69.255.89` |
| Salida por IPv6 | Sale por la dirección propia de la VPS |
| HTTPS de salida a GitHub, al apt de Debian y al repositorio de Caddy | Funciona |
| UDP de salida (DNS a 1.1.1.1) | Funciona. El túnel de WireGuard de «Registros» puede salir |
| TCP de salida a 25, 465 y 587 (Gmail) | Bloqueado. No afecta: el correo sale por la API HTTPS de Equipaggio |
| SSH por el 7511 de IPv4 | Inestable. Una vez se cortó durante varios minutos (`Timeout before authentication` en `sshd`) mientras el 22 por IPv6 respondía. En otra prueba, de 8 conexiones seguidas entraron 6, tardando entre 3 y 30 s; la 7.ª se cerró y la 8.ª no conectó. El 2026-12-10, de 20 conexiones seguidas entraron las 20, en 1 s cada una. La causa de los cortes no se conoce |
| IP de origen por el 7511 | `sshd` ve la IP pública real del cliente: el reenvío del NAT conserva el origen |
| Latencia desde México | El 2026-11-20, una sola medición dio 290 ms por IPv4 y 72 ms por IPv6. El 2026-12-10 no se repitió: el ping da 77 ms por IPv4 y 72 ms por IPv6. Ver «Rendimiento» |

### Rendimiento

Se midió el 2026-12-10, desde la PC en Infinitum (México), contra un servidor de prueba en la VPS
con HTTP en el 8080 y HTTPS en el 8443, que leía el encabezado PROXY v2 si venía. El camino IPv4
entra por el HAProxy de TierHive (`navetta.equipaggio.net`, `80→8080` y `443→8443`), y el IPv6 va
directo a la VPS. Son 20 peticiones por camino, cada una con una conexión nueva.

| Camino | Ping | Conexión TCP | Hasta el primer byte | Respuestas 200 |
| :--- | :--- | :--- | :--- | :--- |
| HTTP por IPv4, por el HAProxy | 77 ms | 83 ms | 161 ms (151 a 174) | 20 de 20 |
| HTTP por IPv6, directo | 72 ms | 78 ms | 150 ms (140 a 173) | 20 de 20 |
| HTTPS por IPv4, por el HAProxy | 77 ms | 85 ms | 321 ms (307 a 337) | 20 de 20 |
| HTTPS por IPv6, directo | 72 ms | 80 ms | 314 ms (287 a 561) | 20 de 20 |

| Prueba | Resultado |
| :--- | :--- |
| Lo que agrega el HAProxy | De 5 a 10 ms por petición. La medición de 290 ms del 2026-11-20 no se repitió |
| Descarga de 10 MB por HTTPS, tres veces por camino | Por IPv4, 30, 31 y 10 Mbit/s; por IPv6, 44, 14 y 10 Mbit/s. Varía mucho entre corridas, y no hay una diferencia clara entre los dos caminos |
| IP del visitante por el HAProxy | Llega en el PROXY v2, en el 80 y en el 443 |
| SSH: 20 conexiones por el 7511 de IPv4 y 20 por el 22 de IPv6 | 20 de 20 en cada uno, con 1 s de media. Por IPv6, la más lenta tardó 1,4 s |
| Lo que no se midió | El disco (IOPS «Low») y la CPU del plan. El NAT no los cambia, pero limitan a PostgreSQL |

El NAT no cambia el rendimiento de la red. Lo que sí cambia por IPv4 es que no hay HTTP/3 ni TURN.

### Clientes por IPv6

Se probó el 2026-12-10 qué clientes llegan a la VPS solo por IPv6: un servidor HTTP en la VPS
respondía con la dirección de origen, y cada cliente se conectaba a la IPv6 literal.

| Cliente | Red | IPv6 propia | Llega por IPv6 |
| :--- | :--- | :--- | :--- |
| PC con Windows | Infinitum, en casa | Sí | Sí, por HTTP y al TCP 22 |
| Teléfono con Android 12 | Wi-Fi de la misma casa | Sí | Sí, por HTTP, con el navegador y al TCP 22 |
| Teléfono con Android 12 | Datos de Telcel | No: `test-ipv6.com` da 0/10 | No |

En Telcel, el APN de internet del teléfono pide IPv4/IPv6 y la red le da solo IPv4; las conexiones
IMS de la misma línea sí reciben IPv6. Una máquina con solo IPv6 deja fuera a ese teléfono: el
camino por IPv4 hace falta.

### HAProxy en modo TCP

| Prueba | Resultado |
| :--- | :--- |
| HTTPS por la IP compartida | Llega a la VPS el TLS cerrado, con el certificado propio de la VPS |
| IP del visitante | El encabezado PROXY v2 trae la IP pública real, en el 443 y en el 80 |
| Origen en la VPS | `10.0.0.57`, la dirección del HAProxy de Beauharnois en la red de TierHive |
| Chequeos de salud | Cada 2 s, al 443 y al 80, con PROXY v2 tipo `LOCAL`. Sin backend vivo, el HAProxy responde 503. Cuando el backend vuelve, la primera petición puede fallar, hasta que los chequeos lo dan por vivo |
| El 80 | Pasa por HTTP: el HAProxy reescribe los nombres de las cabeceras en minúsculas |
| Un `Host` que no está registrado, como la IP compartida | El HAProxy responde 404 y no reenvía a ninguna VPS |

### Caddy 2.11.9 con PROXY protocol

Configuración probada, en el mismo puerto para los dos caminos:

```caddyfile
{
	servers {
		listener_wrappers {
			proxy_protocol {
				allow 10.0.0.57/32
				fallback_policy reject
			}
			tls
		}
	}
}

http:// {
	redir https://{host}{uri} 308
}
```

| Prueba | Resultado |
| :--- | :--- |
| HTTPS por TierHive | Caddy ve la IP real y se la pasa al servidor en `X-Forwarded-For`, con `X-Forwarded-Proto: https` |
| HTTP por TierHive | 308 a HTTPS |
| HTTPS y HTTP directos por IPv6, sin encabezado | Funcionan, con la IPv6 real del visitante |
| Un encabezado PROXY falso desde fuera de `allow`, por IPv6 | Caddy corta la conexión, en el 443 y en el 80 |
| Chequeos de salud | Solo dejan una línea en el nivel `debug`; en el nivel por defecto no queda nada |
| `allow` con `10.0.0.0/8` y con `10.0.0.57/32` | Los dos funcionan |
| Certificado de Let's Encrypt (staging) por IPv6, solo con HTTP-01 | Emitido. Caddy atiende `/.well-known/acme-challenge/` con el sitio `http://` explícito |
| Certificado de Let's Encrypt (staging) por IPv6, solo con TLS-ALPN-01, con una cuenta nueva | Emitido |
| HTTP/3 | Caddy lo sirve con esta configuración: `listener_wrappers` no toca QUIC. Se probó desde la misma VPS hacia su IPv6; que el UDP entra por IPv6 se probó aparte, en el 3478 |
| Sin el bloque `http://` | El HTTP por TierHive recibe **400**. El servidor de redirección que Caddy crea solo no recibe los `listener_wrappers` (`caddy adapt` no lo muestra) y lee el encabezado PROXY como si fuera la petición |

## Cómo quedaría una máquina NAT

| Camino | IPv6 | IPv4 |
| :--- | :--- | :--- |
| Web | AAAA a la VPS, directo, con HTTP/3 | A a la IP de la región, por el HAProxy en modo TCP, sin HTTP/3 |
| Certificado | Caddy, por ACME: Let's Encrypt valida siempre primero por IPv6 cuando el host tiene AAAA | Solo con HTTP-01 y si el IPv6 no responde a tiempo; otro error no se reintenta por IPv4 |
| SSH (consola, receptora) | 22 | El puerto reenviado, como el 7511 |
| TURN | Funciona | No funciona: no hay UDP reenviado |
| Journal a Equipaggio | Sale | Sale |

## Qué cambiaría en Canone

Cada punto lleva la opción que se recomienda. Nada de esto está decidido.

| # | Pieza | Cambio propuesto |
| :--- | :--- | :--- |
| 1 | `despliegue.md`, sección nueva «Máquina detrás de NAT» | Un procedimiento optativo, no una convención: empieza con «Cuando la máquina no tiene IPv4 propia» pide al proveedor lo de «Qué pedirle a un proveedor NAT» y sigue en orden con pedir la IPv6 y fijarla con `ipv6.py`, registrar cada host en el proxy TCP del proveedor y validarlo, instalar con `--proxy`, poner el puerto del SSH en consola y en la receptora, y lo que se pierde (TURN y HTTP/3 por IPv4). Una máquina con IPv4 propia no lo lee |
| 2 | `install.py --proxy <cidr>` | Escribir en el `Caddyfile` el bloque global de `proxy_protocol` con `allow <cidr>` y `fallback_policy reject`, más el sitio `http://` que redirige con 308. Sin `--proxy`, el `Caddyfile` queda como hoy |
| 3 | `despliegue.md`, «Caddy» | Decir que con `--proxy` la redirección a HTTPS es la del sitio `http://`, no la que Caddy crea sola, y por qué |
| 4 | `despliegue.md`, «Firewall» | Sin cambio: el proxy entra por el 80 y el 443, que ya están abiertos |
| 5 | Script nuevo `ipv6.py <dirección>/64 <puerta de enlace>`, de quien prepara la máquina, como `swap.py` | Escribe `/etc/netplan/60-ipv6.yaml`, con modo 600, y corre `netplan apply`. Es un archivo aparte, porque cloud-init escribe el suyo. `uninstall.py machine` lo borra |
| 6 | consola | Las claves y los pasos de «Cómo lo maneja consola» |
| 7 | `backup.sh` y `backup.ps1` | Sin cambio de código: el puerto va en el `~/.ssh/config` de la receptora, con un `Host` que nombra al servidor |
| 8 | `despliegue.md`, «Coturn» | Decir que `--turn-ip` no alcanza detrás de un NAT sin UDP reenviado, y que entonces TURN solo sirve por IPv6 |
| 9 | `despliegue.md`, «Cumplimiento» | Una prueba en `infra.yml` del `Caddyfile` con `--proxy`: la IP real con el encabezado desde `allow`, el corte con un encabezado de otro origen, el acceso directo sin encabezado y la redirección por HTTP |

## Evaluación

Esto es una recomendación y no está decidido.

### Costo contra operación

| Factor | Evaluación |
| :--- | :--- |
| Ahorro | Unos USD 1,5 al mes contra lo que cuesta una VPS barata con IPv4 propia: pocos dólares por máquina. Los precios de otros proveedores no se verificaron |
| Rendimiento | Igual en los dos caminos (ver «Rendimiento»). Lo único que pierde el camino IPv4 es HTTP/3 |
| Clientes solo con IPv4 | Entran por el HAProxy sin perder velocidad. Es el caso de los datos de Telcel |
| Llamadas | TURN no funciona por IPv4. Una llamada desde datos de Telcel que necesite relay no conecta |
| Producción | Lo decide quien despliega. Las reglas de uso de TierHive la prohíben y no tiene SLA |
| Operación | Los pasos de cada host se hacen a mano en el panel, porque TierHive no tiene API. La VPS de prueba quedó inactiva sin aviso y hubo que reactivarla en el panel. El SSH por el 7511 se cortó en dos pruebas y anduvo bien en las dos últimas, y la causa no se conoce |
| Costo para Canone | `--proxy`, `ipv6.py`, tres claves de consola y una prueba más en `infra.yml`, que hay que mantener aunque solo se usen en desarrollo |

### Pasar de una VPS NAT de desarrollo a una de producción con IPv4

Como TierHive prohíbe producción, la de producción es otra máquina, y `despliegue.md` ya pide
instalar otra vez para pasar a producción («una máquina que pasa a producción se instala otra vez
sin la bandera»).

| Pieza | Qué cambia |
| :--- | :--- |
| Código de la app (repositorio) | Nada: Caddy entrega la IP real en `X-Forwarded-For` en los dos casos |
| `install.py` | Se corre sin `--proxy` ni `--development`, igual que en toda máquina de producción |
| Consola | `VPS_SSH_PORT`, `VPS_IPV6` y `VPS_PROXY` quedan vacías, y `VPS_IP` pasa a ser la IPv4 nueva |
| DNS | `update_cloudflare` apunta el A a la máquina nueva. El AAAA se borra o se apunta a la IPv6 de la nueva: si queda, los clientes con IPv6 siguen llegando a la de desarrollo. Los TXT `_tierhive-validation` se borran a mano |
| Equipaggio | Se registra la llave del túnel de WireGuard de la máquina nueva, con su `--logs-ip`, y se da de baja la de la vieja: `install.py` genera una llave por máquina |
| Receptora | Se quita el `Host` con el puerto de su `~/.ssh/config`, acepta la llave de host del servidor nuevo, y su llave va en `/etc/<app>/receivers` de la máquina nueva. Se recomienda un repositorio de restic nuevo, para no mezclar los respaldos de desarrollo con los de producción |
| TierHive | Se borran los hosts del HAProxy y se da de baja la VPS |

Pasar a producción no cuesta nada extra en la app. El costo es lo que Canone mantiene.

### Recomendación

Para desarrollo, se recomienda adoptarlo como procedimiento optativo (punto 1 de «Qué cambiaría en
Canone») en una app sin llamadas. Rinde igual que una máquina con IPv4 propia y se pasa a
producción sin tocar la app.

En una app con llamadas, se recomienda que la máquina de desarrollo tenga IPv4 propia: con NAT no
se pueden probar las llamadas por relay desde datos móviles, que es justo el caso que más falla.

Salvedades:

- El ahorro por máquina es chico. El costo de mantener las piezas en Canone es fijo, y conviene
  solo si va a haber más de una máquina de desarrollo así.
- El disco y la CPU del plan no se midieron.

## Otros proveedores NAT

Esta sección sale de leer foros y documentación, no de pruebas: solo TierHive se probó.

### Qué vale para cualquier VPS NAT

| Hallazgo | Por qué no depende del proveedor |
| :--- | :--- |
| Una IPv4 compartida con pocos puertos reenviados | Es lo que define a una VPS NAT |
| El SSH por un puerto que no es el 22 | Sale de lo anterior |
| El 80 y el 443 por IPv4 piden un intermediario | No son de la VPS: hace falta el proxy del proveedor o un túnel |
| El camino IPv4 hace falta | Los datos de Telcel no dan IPv6 («Clientes por IPv6») |
| Sin UDP reenviado no hay TURN por IPv4 | Es de coturn, no del proveedor |
| La reputación de la IPv4 es compartida | Otro cliente puede hacer que la bloqueen. Lo dicen los foros; no se probó |
| Pasar a producción no toca la app | Es de Canone, no del proveedor |

### Qué pedirle a un proveedor NAT

| Requisito | Qué pasa sin él |
| :--- | :--- |
| Un proxy TCP para el 80 y el 443 con PROXY protocol, que no abra el TLS | `--proxy` no sirve, y el camino IPv4 hay que diseñarlo de nuevo (ver «Los proxies para IPv4») |
| La dirección desde la que llega ese proxy | No hay qué poner en el `allow` de `--proxy` |
| IPv6 propia | Sin ella, la máquina no tiene camino directo, ni HTTP/3, ni TURN |
| KVM, no LXC ni OpenVZ | En un contenedor, nftables y el WireGuard de «Registros» pueden no funcionar. Es una inferencia: no se probó |
| Reglas de uso que permitan lo que se va a correr | Igual que con TierHive, que prohíbe producción |
| UDP reenviado, si se quiere TURN por IPv4 | Optativo: con él sirve `--turn-ip` |

### Compañías

Salen de hilos de LowEndTalk de 2024 y 2025. No se verificaron el stock, los precios ni las
condiciones.

| Tipo | Compañías | Nota |
| :--- | :--- | :--- |
| VPS NAT | KhanWebHost (KVM y OpenVZ), Gullo's Hosting, AsiaVM, Meegie, NatVPS.net (de WebHorizon), natvps.cc (LXC), Pulsar67 | En ningún hilo aparece un proxy TCP con PROXY protocol como el de TierHive |
| Solo IPv6, sin NAT | Hetzner (la IPv4 es optativa, unos €0,50 menos), BuyVM, CloudCone, Vultr (dato de 2019) | No tienen proxy para IPv4: los clientes con solo IPv4 no llegan, salvo con el proxy de Cloudflare delante |

Varios proveedores chicos usan el panel Virtualizor, que tiene «Domain Forwarding» y parece usar
HAProxy. Su documentación no se pudo leer: no se sabe si manda PROXY protocol.

### Los proxies para IPv4

| Solución | TLS de punta a punta | Certificado propio | IP real del visitante | Para Canone |
| :--- | :--- | :--- | :--- | :--- |
| IPv4 propia, la referencia | Sí | Sí | Sí | La mejor |
| Proxy TCP con PROXY protocol, el de TierHive | Sí | Sí, de Caddy | Sí, en el encabezado PROXY | La mejor de las NAT: solo pide `--proxy` |
| Proxy TCP por SNI, sin PROXY protocol | Sí | Sí | No: la app ve la del proxy | Peor: se pierden el límite de intentos por IP, el registro de accesos y la detección de abuso |
| Proxy HTTP que abre el TLS | No: el proveedor ve el tráfico | No, el del proveedor | En `X-Forwarded-For`, si lo manda | Mala: el proveedor puede leer contraseñas y sesiones |
| Proxy de Cloudflare o Cloudflare Tunnel | No: Cloudflare abre el TLS | Sí, en el origen | En `CF-Connecting-IP` | Aceptable, pero Canone tendría que confiar en Cloudflare y cambiar su diseño |
| Solo puertos reenviados | Sí | Sin el 80 ni el 443 no hay ACME por IPv4 | Sí | No sirve para la web: nadie entra por `https://dominio:7512` |

El proxy TCP con PROXY protocol es el único de los NAT que no cambia el modelo de seguridad de
Canone. Sus desventajas están comprobadas: el panel lo marca experimental y en pocas regiones, no
hay HTTP/3 por IPv4, la primera petición después de volver el backend puede dar 503, se configura a
mano y es propio de TierHive.

## Dónde irían las convenciones

Es un plan: nada está decidido. El objetivo es que adoptarlo y dejarlo se hagan con pocos cambios
fuera de sus propios archivos.

### Una página propia

Se recomienda una página nueva, `plataformas/nat.md`, «Máquina detrás de NAT», con
`despliegue.md` como página madre: hereda sus convenciones y escribe solo lo que cambia detrás de
NAT. Su alcance la vuelve optativa: cubre una máquina sin IPv4 propia, y otra máquina no la lee.

Con este plan, los puntos 1, 3 y 8 de «Qué cambiaría en Canone» van en `nat.md` y no en
`despliegue.md`.

Salvedad: una página de `plataformas/` escribe convenciones, no procedimientos. El «procedimiento»
queda como convenciones con su condición («Detrás de NAT, …») y con el orden de los programas, como
la sección «Máquina» de `despliegue.md` escribe `authorize.py`, `packages.py` y `swap.py`.

### Archivos propios

| Archivo | Qué es |
| :--- | :--- |
| `plataformas/nat.md` | Las convenciones, con su línea «Plantilla:» y su tabla «Cumplimiento» |
| `plantilla/infra/ipv6.py` | Fija la IPv6 |
| `plantilla/infra/proxy.caddy` | El bloque global de `proxy_protocol` y el sitio `http://` que redirige con 308 |
| `scripts/infra/proxy.sh` | La prueba del punto 9 |

`ipv6.py` sirve también para una VPS sin NAT cuya IPv6 no venga configurada. Se recomienda dejarlo
en `nat.md` mientras el único caso probado sea TierHive, y pasarlo a `despliegue.md` si aparece
otro.

### Costuras en archivos compartidos

Cada línea que se agrega en un archivo compartido lleva el comentario `# nat.md`, como el código
de Canone ya cita su página: `grep -rn "nat.md"` encuentra todas.

| Archivo | Qué se agrega |
| :--- | :--- |
| `plataformas/README.md`, «Páginas» | La fila de `nat.md`, que se lee con `despliegue.md` |
| `plataformas/despliegue.md`, «Máquina» | Una línea: una máquina sin IPv4 propia sigue además `nat.md` |
| `plantilla/README.md`, fila de `infra/` | `ipv6.py` en la lista de programas |
| `plantilla/infra/install.py` | El argumento `--proxy` y una función que escribe `proxy.caddy` |
| `plantilla/infra/uninstall.py` | Borrar `proxy.caddy` y `/etc/netplan/60-ipv6.yaml` |
| `plantilla/infra/Caddyfile` | Una línea `import` al principio, que sin `--proxy` no importa nada. Sin probar: si Caddy no toma un bloque global importado, `install.py` lo escribe al principio del `Caddyfile` |
| `.github/workflows/infra.yml` | Un job `proxy` que corre `scripts/infra/proxy.sh` |
| consola (otro repositorio) | Las tres claves y su código, marcados igual |

### Dejarlo

Se borran los cuatro archivos propios, se quitan las costuras que da `grep -rn "nat.md"` y la
fila de `plataformas/README.md`, y se escribe un ADR que diga por qué se dejó.

## Cómo lo maneja consola

Esta sección sale de leer el código de consola. No se probó. Es una propuesta, igual que «Qué
cambiaría en Canone»: nada está decidido.

Se recomienda que consola no reciba una marca de «VPS NAT», sino tres claves opcionales en `.consola/config.env`,
y cada una describe una sola cosa de la máquina. Una marca no sirve porque lo que cambia son cuatro
cosas separadas (el puerto del SSH, la IPv6, el proxy y TURN), y otro proveedor con NAT puede
traer otra combinación. Con las tres claves vacías, consola hace lo mismo que hoy.

| Clave | Qué es | Qué hace consola con ella |
| :--- | :--- | :--- |
| `VPS_SSH_PORT` | El puerto del SSH, vacío para el 22. En TierHive, el 7511 | `Remote` agrega `-p` a cada `ssh`, incluidos los túneles, la terminal externa y la entrada con contraseña de «Poner la llave», y `-P` a cada `scp`. `forget_host` borra `[host]:puerto` de `known_hosts`: con otro puerto, `ssh-keygen -R host` no encuentra la entrada |
| `VPS_IPV6` y `VPS_IPV6_GATEWAY` | La dirección `/64` que el proveedor asigna a la VPS y su puerta de enlace | Un paso nuevo, «Poner la IPv6», corre `ipv6.py` en `bootstrap_vps` antes de `packages.py`. `update_cloudflare` escribe además el AAAA de cada host, sin proxy, igual que el A. Sirve también para una VPS que no está detrás de NAT |
| `VPS_PROXY` | La dirección del proxy TCP del proveedor, como `10.0.0.57/32` | `canone.install_args` agrega `--proxy` |

`VPS_IP` sigue siendo la IPv4 pública, la del SSH y la del registro A. En TierHive las dos son
`158.69.255.89`, así que el modo «VPS» de `update_cloudflare` ya apunta el A al lugar correcto.

Con `VPS_PROXY` puesto y una app con llamadas (la que declara `turn_secret`), la revisión previa
avisa que TURN solo sirve por IPv6 y no ofrece `TURN_IP`.

Lo que sigue a mano, porque TierHive no tiene API, se hace una vez por máquina:

| Paso | Dónde |
| :--- | :--- |
| Pedir la `/64` y asignar la dirección a la VPS | Panel de TierHive, «IPv4 & IPv6 Config» |
| Agregar cada host en modo TCP, con su región | Panel de TierHive, «HAProxy» |
| Crear el TXT `_tierhive-validation.<host>` y validar | Cloudflare, y después el panel |
| Backend: la VPS, `443→443` y `80→80` | Panel de TierHive |

Consola podría escribir el TXT con su token de Cloudflare. Se recomienda no hacerlo: se escribe
una vez por host, y el valor solo aparece en el panel.

## Preguntas abiertas

| Pregunta | Recomendación |
| :--- | :--- |
| ¿`allow` cubre toda `10.0.0.0/8` o solo la dirección del HAProxy? | Solo la dirección observada, `10.0.0.57/32`, que se probó. No se sabe si la VPS de otro cliente alcanza la nuestra por la red de TierHive, y con `/8` podría falsificar la IP del visitante. Otra región puede tener otra dirección: `--proxy` acepta varias |
| ¿Se acepta TierHive para producción? | No, por sus propias reglas de uso. Para desarrollo y pruebas, sí |
| ¿Consola entra por el 7511 de IPv4 o por el 22 de IPv6? | Por IPv4, con `VPS_SSH_PORT`: llega desde cualquier red, y la PC o el CI pueden no tener IPv6. Si la inestabilidad del 7511 molesta en el uso, se agrega aparte una clave para entrar por IPv6. `VPS_IP` no sirve para eso, porque también es el registro A |
| ¿Un dominio por host o un comodín? | Un comodín `*.<dominio>` más `<dominio>`, si el modo TCP lo acepta como dice el panel. Si no, uno por host (`<dominio>`, `app.`, `panel.`), cada uno con su TXT |

## Lo que no se probó

Nada de esto cambia el plan:

| Qué | Por qué no hace falta para decidir |
| :--- | :--- |
| ACME por el camino IPv4 de TierHive | Let's Encrypt valida primero por el IPv6, que se probó, y solo pasa al IPv4 cuando la conexión por IPv6 no responde a tiempo. Por TierHive llegan el HTTP y el TLS sin abrir, que son los que usan HTTP-01 y TLS-ALPN-01. Probarlo pide un host con solo registro A hacia TierHive, y `navetta.equipaggio.net` apunta a Cloudflare, con proxy, hacia un servidor de IONOS en uso |
| Un comodín en el modo TCP | Un dominio por host funciona, como se probó con `navetta`. El comodín solo ahorra registros TXT |
| `install.py` completo en la VPS | Lo que el NAT cambia es la red. `install.py` en Debian 13 ya se prueba en `infra.yml` |

## La VPS de prueba

| Dato | Valor |
| :--- | :--- |
| Panel | `control.tierhive.com`, VPS «Beauharnois Debian 01» (`kvm20977`). El 2026-12-10 estaba inactiva y no respondía por IPv4 ni por IPv6 hasta reactivarla en el panel |
| SSH | `ssh root@158.69.255.89 -p 7511`, o `ssh root@2a11:6c7:2600:9103::2` mientras la IPv6 siga puesta |
| Red | Privada `10.19.47.2/24`, puerta `10.19.47.1`. IPv6 `2a11:6c7:2600:9103::2/64`, puerta `2a11:6c7:2600:9103::1`, fija en `/etc/netplan/60-ipv6.yaml` |
| HAProxy | `navetta.equipaggio.net` en modo TCP, región Beauharnois, `443→:8443` y `80→:8080` hacia `10.19.47.2` |
| Cloudflare | TXT `_tierhive-validation.navetta.equipaggio.net`. El registro A de `navetta` no se tocó |
| Contraseña de `root` | La inicial de TierHive, sin cambiar hasta producción; no se escribe aquí. `install.py` la bloquea al instalar |
| Lo que quedó | La llave `servidor@equi-1` en `/root/.ssh/authorized_keys`. Caddy, los servidores de prueba, sus archivos y la CA local de Caddy se borraron |

## Fuentes

- [TierHive](https://tierhive.com/) y su [Acceptable Use Policy](https://tierhive.com/acceptable-use.php)
- [Caddy 2.11.9, `proxy_protocol`](https://raw.githubusercontent.com/caddyserver/caddy/v2.11.9/modules/caddyhttp/proxyprotocol/listenerwrapper.go)
- [The PROXY protocol, versions 1 & 2](https://www.haproxy.org/download/2.9/doc/proxy-protocol.txt)
- [Let's Encrypt, IPv6 Support](https://letsencrypt.org/docs/ipv6-support/)
- [SSD Nodes, NAT VPS](https://www.ssdnodes.com/learn/lang/id/nat-vps-what-a-shared-ip-server-can-run)
- [SIDN, IPv4 increasingly optional on virtual private servers](https://www.sidn.nl/en/news-and-blogs/ipv4-increasingly-optional-on-virtual-private-servers)
- LowEndTalk: [proveedores NAT](https://lowendtalk.com/discussion/comment/4502614/), [NatVPS.net](https://www.lowendtalk.com/discussion/173094/natvps-net-ipv6-nat-ipv4-vps-switzerland-hong-kong-singapore-netherlands-poland-usa), [Hetzner solo IPv6](https://lowendtalk.com/discussion/comment/4602636/)
- [NANOG, Vultr solo IPv6 (2019)](https://seclists.org/nanog/2019/May/166)
- [bestusavps, BuyVM y CloudCone](https://bestusavps.com/blog/ipv4-vs-ipv6-vps/)
- [Virtualizor, Domain Forwarding](https://www.virtualizor.com/docs/admin/manage-vps-domain-forwarding)
