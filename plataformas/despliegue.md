# Despliegue

Cómo se publica cada versión y cómo queda la máquina que la corre. Una máquina aloja un solo producto: su servidor y sus superficies web. `<app>` es el nombre del repositorio del producto.

## Proyecto

Estándar: el [*Filesystem Hierarchy Standard*](../fuentes/fhs/fhs-3.0.txt) 3.0.

- El nombre de un programa de la app en `/usr/local/sbin` empieza por el nombre de la app, como `<app>-deploy`.
- La configuración propia de la app va en una carpeta suya, `/etc/<app>/` ([FHS §3.7.1](../fuentes/fhs/fhs-3.0.txt)).
- Lo que existe solo mientras la máquina corre, como un socket o la petición de la receptora, va en una carpeta de su programa en `/run` ([FHS §3.15.1](../fuentes/fhs/fhs-3.0.txt) y [§3.15.2](../fuentes/fhs/fhs-3.0.txt)).
- Un programa que lanza quien administra, como `deploy.py` y `database.py`, va en `/usr/local/sbin`, y uno que solo lanza otro programa, como `backup-request`, en `/usr/local/lib/<app>/` ([FHS §3.16.1](../fuentes/fhs/fhs-3.0.txt) y [§4.6.1](../fuentes/fhs/fhs-3.0.txt)).
- La app no crea carpetas ni archivos especiales en `/` ([FHS §3.1](../fuentes/fhs/fhs-3.0.txt)).
- Nada que se ejecuta va en `/etc` ([FHS §3.7.2](../fuentes/fhs/fhs-3.0.txt)).
- Lo que la máquina sirve, las versiones y los instalables, va en `/srv/<app>/` ([FHS §3.17.1](../fuentes/fhs/fhs-3.0.txt)).
- Lo que se instala fuera de los paquetes de Debian, como uv y los programas de la app, va en `/usr/local` ([FHS §4.9.1](../fuentes/fhs/fhs-3.0.txt)).
- Una caché que se puede rehacer, como la de restic, va en `/var/cache` ([FHS §5.5.1](../fuentes/fhs/fhs-3.0.txt)).
- El estado de la app va en sus carpetas de `/var/lib`, y nadie lo edita para configurarla ([FHS §5.8.1](../fuentes/fhs/fhs-3.0.txt)).

- La máquina queda así:

```
/etc/
├── <app>/
│   ├── allowed_signers
│   ├── development                 solo en desarrollo
│   └── receivers                   las llaves de las receptoras
├── apt/
│   ├── apt.conf.d/
│   │   ├── 20auto-upgrades
│   │   ├── 51caddy-upgrades
│   │   └── 52automatic-reboot
│   ├── keyrings/
│   │   └── caddy.asc
│   ├── preferences.d/
│   │   └── caddy.pref              la serie de Caddy
│   └── sources.list.d/
│       └── caddy.sources
├── caddy/
│   ├── Caddyfile
│   └── sites/
│       ├── <app>.caddy             el sitio de <dominio>
│       └── <app>/
│           └── <app>-<pieza>.caddy
├── credstore.encrypted/
│   ├── <app>/
│   │   └── <campo>                 uno por campo de Settings
│   ├── <app>-migrate/
│   │   └── database_url
│   ├── <app>-backup/
│   │   └── restic_password
│   ├── <app>-stats/
│   │   └── api_key                 solo con landing
│   └── <app>-deploy/
│       └── github_token            solo con --private
├── fstab                           la línea de /swapfile
├── nftables.conf
├── nftables.d/
│   ├── central.nft                 solo con --central
│   ├── mail.nft                    solo con --mail
│   └── turn.nft                    solo con TURN
├── postfix/
│   ├── main.cf                     solo con --mail
│   └── master.cf                   solo con --mail
├── postgresql/17/main/
│   ├── conf.d/
│   │   └── <app>.conf
│   ├── pg_hba.conf                 la línea de <app>_read
│   └── pg_ident.conf               la línea de la cuenta que administra
├── ssh/
│   ├── authorized_keys/
│   │   └── <admin>                 las llaves de la cuenta que administra
│   └── sshd_config.d/
│       ├── 00-<app>.conf           solo llaves, y root no entra
│       └── <app>-receiver.conf
├── sysctl.d/
│   └── valkey.conf
├── sysusers.d/
│   ├── <app>.conf
│   └── <app>-stats.conf            solo con landing
├── systemd/
│   ├── journal-upload.conf.d/
│   │   └── 00-<app>.conf           solo con --logs
│   ├── journald.conf.d/
│   │   └── 00-<app>.conf
│   ├── resolved.conf.d/
│   │   └── 00-<app>.conf
│   └── system/
│       ├── <app>*.service, <app>*.timer, <app>-backup.path, <app>-peers.path
│       ├── <app>.service.d/
│       │   └── central.conf        solo con --central
│       ├── <app>-backup.service.d/
│       │   └── stats.conf          solo con landing
│       ├── <app>-task@<tarea>.timer.d/
│       │   └── calendar.conf       una por tarea de TIMERS
│       ├── <app>-browser@<tarea>.timer.d/
│       │   └── calendar.conf       una por tarea de BROWSER_TIMERS
│       ├── systemd-journal-remote.service.d/
│       │   └── <app>.conf          solo con --central
│       ├── systemd-journal-remote.socket.d/
│       │   └── <app>.conf          solo con --central
│       ├── systemd-journal-upload.service.d/
│       │   └── <app>.conf          solo con --logs
│       └── valkey-server@<app>.service.d/
│           └── group.conf
├── tmpfiles.d/
│   ├── <app>.conf
│   ├── <app>-central.conf          solo con --central
│   └── <app>-stats.conf            solo con landing
├── turnserver.conf                 solo con TURN
├── valkey/
│   └── valkey-<app>.conf
└── wireguard/
    ├── central.conf                solo con --central
    └── logs.conf                   solo con --logs
/root/
├── .cache/uv/                      la caché de uv de deploy.py
└── .ssh/
    └── authorized_keys             solo con authorize.py
/run/
├── <app>-receiver/
│   └── request                     la receptora pide el respaldo
└── valkey-<app>/
    ├── valkey-server.pid
    └── valkey-server.sock
/srv/<app>/
├── current -> releases/<versión>
├── downloads/
│   ├── desktop-<sistema>.<ext>
│   └── <pieza>.apk
└── releases/
    └── <versión>/
        ├── release.json            lo que declara la versión
        ├── server/
        ├── web/, panel/, landing/
        └── <pieza>/                cada pieza en Java y cada PWA
/swapfile                           si la máquina tenía menos swap que memoria
/usr/local/
├── bin/
│   ├── goatcounter                 solo con landing
│   └── uv
├── lib/<app>/
│   ├── backup-request              el único comando de la receptora
│   ├── mail                        solo con --mail
│   └── peers                       solo con --central
├── sbin/
│   ├── <app>-database              database.py
│   └── <app>-deploy                deploy.py
└── share/<app>/
    └── sites/                      los sitios que deploy.py completa y copia a sites/ de Caddy
/var/
├── cache/private/<app>-backup/     la caché de restic
├── log/
│   ├── journal/remote/             el journal de cada máquina, solo con --central
│   └── <app>-stats/
│       └── access.log              las páginas de la landing, solo con landing
└── lib/
    ├── <app>/
    │   ├── files/
    │   ├── last-backup             su fecha es la del último respaldo
    │   └── peers/                  solo con --central
    │       └── peers.conf
    ├── <app>-dump/
    │   └── <app>.dump
    ├── <app>-stats-dump/           solo con landing
    │   └── <app>_stats.dump
    └── valkey/
        └── <app>.rdb
```

Plantilla: [plantilla/infra/](../plantilla/infra/), con las unidades, los sitios de Caddy, la configuración de Valkey, `install.py`, que los instala, `credentials.py`, que cifra las credenciales, `deploy.py`, que instala cada versión, `database.py`, que vacía la base de una máquina en desarrollo y restaura un respaldo, `packages.py`, que instala los paquetes de la máquina, `swap.py`, que le da tanto swap como memoria, `uv.py`, que instala uv, `goatcounter.py`, que instala GoatCounter, `authorize.py`, que deja entrar a `root` con una llave antes de `install.py`, y `uninstall.py`, que deshace todo eso; [plantilla/receiver/](../plantilla/receiver/), que corre en la receptora, [plantilla/.github/workflows/release.yml](../plantilla/.github/workflows/release.yml), [plantilla/scripts/play.py](../plantilla/scripts/play.py), que sube cada app de `mobile/` a Play y baja su APK universal, [plantilla/scripts/apple.py](../plantilla/scripts/apple.py), que instala en el runner el certificado y el perfil de Apple, arma y notariza el DMG de macOS y sube la versión de iOS a App Store Connect, y [plantilla/scripts/java.py](../plantilla/scripts/java.py), que compila cada pieza en Java de [java.md](java.md).

## Caddy

Estándar: de OWASP, el [*HTTP Security Response Headers Cheat Sheet*](../fuentes/owasp/HTTP_Headers.md).

- Cada superficie tiene su ruta en `<dominio>`: `landing` en `/`, `web` en `/web/` y `panel` en `/panel/`, y `/web` y `/panel` llevan a la suya. `/api/*` va al servidor de la app, en el mismo origen que la web ([autenticacion.md](autenticacion.md#sesión)), y `/downloads/*`, a `/srv/<app>/downloads/`. Con `landing`, `/stats/` es el panel de las [Estadísticas](#estadísticas), y `/stats` lleva a él.
- Sin `landing`, `/` lleva a `/web/`, o a `/panel/` si tampoco hay `web`. Una ruta que ninguna pieza sirve responde 404.
- Una app de `mobile/` que el repositorio publica en la web es una PWA en su propia ruta de `<dominio>`, `/<nombre>/`, que no es `/web/` ni `/panel/`. `deploy.py` sirve en ella `current/<pieza>/` con el bloque `piece`, que responde su `200.html` a una ruta que no es un archivo, porque la URL de la PWA es la ruta de la app ([flutter.md](flutter.md#web)), y lleva `/<nombre>` a `/<nombre>/`. Su CSP va en su `index.html` ([flutter.md](flutter.md#web)).
- Cada app de `mobile/` que se descarga fuera de la tienda, la que su versión publica como APK, tiene una ruta sin el nombre de su archivo, que lleva a `/downloads/<pieza>.apk`: `mobile-<nombre>` en `/downloads/<nombre>`, y la única app, también en `/downloads/`.
- En `/etc/caddy/sites/` quedan solo los sitios de la versión activa, y con `landing`, el suyo: lo demás con el nombre de la app se borra. Los escribe `deploy.py` desde los que `install.py` deja en `/usr/local/share/<app>/sites/`. Si Caddy no los acepta, vuelven los que estaban.
- Caddy pone las cabeceras con la directiva `header`, para la web y para la API.
- Caddy corta el cuerpo de `/api/*` con `request_body`: 10 MB en una petición `multipart/form-data`, la forma en que se sube un archivo ([transversal.md](transversal.md#archivos)), y 1 MB en las demás. Lo que pasa del límite no llega a Python.
- Un servidor con un recurso cuyo archivo pasa de 10 MB declara en `config.py` la constante `UPLOAD_MB`, los megabytes de la petición más grande, y la versión que la trae la aplica al desplegarse. Es algo mayor que el máximo del recurso ([fastapi.md](fastapi.md#archivos)), porque la petición lleva además las cabeceras de `multipart` ([ADR-0331](../adr/0331-cada-servidor-declara-su-subida-mas-grande.md)).
- Una petición que pasa el límite recibe 413 de `request_body`, por su `Content-Length` antes de leer el cuerpo, o al cortarlo si no lo declara: un 413 no se reintenta ([transversal.md](transversal.md#reintentos)). [Caddy 2.11.9](https://raw.githubusercontent.com/caddyserver/caddy/v2.11.9/modules/caddyhttp/requestbody/requestbody.go)
- Caddy nunca sirve el directorio de los archivos de los usuarios: cada archivo pasa por el servidor, que aplica los permisos de su recurso.
- Caddy no corta por tiempo una conexión WebSocket: el ping de Uvicorn de «Procesos» cierra la que se cayó.
- Cada archivo de una pieza y de `/downloads/*` lleva `Cache-Control: no-cache`: el navegador guarda su copia y pregunta al servidor antes de usarla, y así una versión nueva llega al abrir la página. Sin esa cabecera, el navegador decide solo cuánto tiempo no pregunta. Un archivo de `_app/immutable/`, donde SvelteKit pone un hash en cada nombre, lleva `public, max-age=31536000, immutable`; uno que no existe no, porque recibe la página de la pieza. [Comprobado](../comprobaciones/despliegue.md)
- `/api/*` lleva `Cache-Control: no-store` si el servidor no puso otro: toda respuesta de la API se trata como sensible ([HTTP Security Response Headers Cheat Sheet, *Cache-Control*](../fuentes/owasp/HTTP_Headers.md)).
- La landing lleva `X-Robots-Tag: index, follow`, y `/web/`, `/panel/`, cada PWA, `/stats/` y `/api/*`, `X-Robots-Tag: noindex, nofollow`: solo la landing es pública ([HTTP Security Response Headers Cheat Sheet, *X-Robots-Tag*](../fuentes/owasp/HTTP_Headers.md)).
- `Permissions-Policy` nombra cada función de *Standardized Features* del [registro del W3C](../fuentes/w3c/permissions-policy-features.md), y `publickey-credentials-create` de Web Authentication Level 3: niega las que la app no usa, y permite con `(self)` las que declara la versión, las del archivo `permissions` de [repositorio.md](../repositorio.md#archivos-del-raíz) ([HTTP Security Response Headers Cheat Sheet, *Permissions-Policy*](../fuentes/owasp/HTTP_Headers.md)).
- Toda respuesta lleva las demás cabeceras de *Security Headers* con los valores que recomienda, y ninguna de las que desaconseja; Caddy quita `Server` y `X-Powered-By`. No lleva `Cross-Origin-Embedder-Policy`: solo habilita el aislamiento entre orígenes, que ninguna pieza usa, y bloquea un iframe de otro origen que no lo declara, como el formulario de pago incrustado. Las teselas de OpenFreeMap no las bloquea. [Comprobado](../comprobaciones/flutter.md) Su `Content-Security-Policy` lleva solo `frame-ancestors 'none'`: la CSP de SvelteKit va en una etiqueta `meta`, que no lo admite ([sveltekit.md](sveltekit.md)). `Set-Cookie` y `Access-Control-Allow-Origin` siguen a [autenticacion.md](autenticacion.md), y las cabeceras de una descarga, a [fastapi.md](fastapi.md#archivos) ([HTTP Security Response Headers Cheat Sheet, *Security Headers*](../fuentes/owasp/HTTP_Headers.md)).

## Configuración

Estándar: [systemd.exec](../fuentes/systemd/systemd.exec.xml) de systemd.

- Las unidades cargan entera la carpeta `/etc/credstore.encrypted/<app>/` con el prefijo `app`: un campo nuevo de `Settings` no cambia las unidades. Cada archivo se llama como su campo y se cifra con `--name=app_<campo>`, el nombre con que lo carga systemd, que `systemd-creds` compara al descifrar. [systemd 257](https://raw.githubusercontent.com/systemd/systemd/v257.13/man/systemd-creds.xml)
- Las credenciales que el servidor no usa, como las de las migraciones, el respaldo y el despliegue, van en otra carpeta: el servidor no las recibe. `<app>-migrate/database_url` también se cifra con `--name=app_database_url`, porque reemplaza al de la carpeta de la app.
- `credentials.py <app>` cifra las credenciales que lee por stdin, una línea `campo=valor` por credencial y el valor sin comillas: cada campo de `Settings` en `<app>/`, `restic_password` en `<app>-backup/` y `github_token` en `<app>-deploy/`, estas dos con su propio nombre en `--name`. Escribe solo los campos que recibe y reinicia el servidor y cada worker que corren, que leen las credenciales al arrancar, así que cambiar un secreto no pasa por `install.py`.
- `credentials.py` falla sin escribir nada si una línea no es `campo=valor`, si un valor está vacío o un campo repetido, o si recibe `database_url`, `mail_secret`, `turn_secret` o `valkey_url`, que escribe `install.py`. Su mensaje nunca lleva el valor.
- Cada campo de `Settings` llega al servicio con `LoadCredentialEncrypted=`, desde `/etc/credstore.encrypted/` y cifrado con `systemd-creds encrypt`: no queda en claro en el disco ([systemd.exec, *Credentials*](../fuentes/systemd/systemd.exec.xml)).
- Ningún secreto llega a una unidad por una variable de entorno ([systemd.exec, *Environment*](../fuentes/systemd/systemd.exec.xml)).

## Correo

- Solo la máquina de Equipaggio entrega correo: `install.py --mail <host>` instala el Postfix de Debian con `/etc/postfix/main.cf` y `master.cf`, y abre el 25 con `/etc/nftables.d/mail.nft`. Sin `--mail` borra ese archivo y `/usr/local/lib/<app>/mail`.
- Postfix se presenta como `<host>` y recibe solo el correo para `<host>` y para cada dominio de `--mail-domain`, como el de las direcciones en que los productos reciben correo; `--mail-domain` sin `--mail` falla. Un dominio nuevo llega a Postfix cuando se vuelve a correr `install.py` con él. No entrega nada en la máquina, y solo el loopback envía por él: la app le pasa cada correo por SMTP en `127.0.0.1:25`.
- Postfix envía solo por IPv4, con `inet_protocols = ipv4`: el PTR y el SPF del host son los de la IPv4 de la máquina.
- Postfix avisa él mismo de cada entrega, con `smtp_discard_ehlo_keywords = dsn`: si el servidor del destinatario anuncia DSN, Postfix le pasa el pedido del aviso de éxito, y muchos no lo mandan. [RFC 3461 §5.2.1 y §5.2.2](https://www.rfc-editor.org/rfc/rfc3461.txt)
- Postfix no convierte el cuerpo a 7 bits, con `disable_mime_output_conversion = yes`: la conversión rompe la firma DKIM que pone la app.
- Postfix acepta mensajes de hasta 25 MiB, con `message_size_limit = 26214400`: el correo más grande que toma la API de Equipaggio, con 10 MiB de adjuntos y dos cuerpos de un millón de caracteres, mide unos 25,3 MB en base64, y el límite por defecto de Postfix es de 10 240 000 bytes.
- Postfix ofrece STARTTLS al recibir, con el certificado de `ssl-cert`, y lo usa al enviar si el otro servidor lo ofrece, sin comprobar su certificado.
- Postfix le pasa cada mensaje que recibe a `/usr/local/lib/<app>/mail`, de a un destinatario y con `X-Original-To`, y el programa lo manda con `POST` a `http://127.0.0.1:8000/api/email-notices`, como `message/rfc822` y con `Authorization: Bearer <mail_secret>`. Si la app no responde con 2xx, sale con 75, y Postfix guarda el mensaje y lo vuelve a intentar.
- `install.py` genera `mail_secret` la primera vez y lo conserva. Va en `/usr/local/lib/<app>/mail`, que solo lee la cuenta de la app, con la que lo corre Postfix, y como la credencial `mail_secret` de la app.

## Coturn

Estándar: [RFC 8656](../fuentes/rfc/rfc8656.txt).

- Solo una app con llamadas usa coturn: `install.py --turn` instala `/etc/turnserver.conf` y abre sus puertos con `/etc/nftables.d/turn.nft`.
- `install.py` genera el secreto de las credenciales la primera vez y lo conserva, para que una credencial ya entregada siga sirviendo. Va en `static-auth-secret` de `/etc/turnserver.conf`, que solo lee el grupo `turnserver`, y como `turn_secret` en la carpeta de credenciales de la app. El `realm` es el dominio de la app.
- En una máquina cuya interfaz tiene solo una dirección privada, porque la pública le llega por NAT, `install.py --turn-ip <pública>` agrega `external-ip=<pública>/<privada>`, con la privada por la que la máquina sale a internet: sin ella, coturn entrega su dirección privada, y la otra parte de la llamada no lo alcanza.
- Si el dominio de la app pasa por un proxy de HTTP, como el de Cloudflare, TURN lleva un nombre propio sin proxy, `turn.<dominio>`: el proxy no reenvía el 3478 ni los puertos de relevo. [Cloudflare](https://developers.cloudflare.com/fundamentals/reference/network-ports/)
- coturn no abre su consola de administración (`no-cli`), que por defecto escucha en el 5766 de la máquina, sin contraseña, para cualquier cuenta de ella. [coturn 4.6.1](https://raw.githubusercontent.com/coturn/coturn/4.6.1/examples/etc/turnserver.conf)
- coturn no envía el atributo `SOFTWARE` (`no-software-attribute`): viaja sin cifrar y nombra su versión.
- coturn exige una credencial en cada petición: solo releva con las temporales (`use-auth-secret`) de [transversal.md](transversal.md#llamadas-de-voz-y-video) ([RFC 8656 §7.2](../fuentes/rfc/rfc8656.txt) y [§21.1.1](../fuentes/rfc/rfc8656.txt)).
- El secreto son 256 bits aleatorios ([RFC 8656 §21.1.2](../fuentes/rfc/rfc8656.txt)).
- coturn escucha solo en el 3478, por UDP y por TCP, sin TLS: WebRTC ya cifra la llamada, y TLS pediría el certificado de Caddy, que vive en una carpeta interna suya ([RFC 8656 §3.1](../fuentes/rfc/rfc8656.txt) y [§21.1.6](../fuentes/rfc/rfc8656.txt)).
- Releva solo por UDP, del 49152 al 65535: WebRTC no releva por TCP ([RFC 8656 §3.1](../fuentes/rfc/rfc8656.txt) y [§7.2](../fuentes/rfc/rfc8656.txt)).
- En la máquina de equipaggio, `install.py --central` le niega a coturn el 51820 por UDP, el del túnel de «Registros», que cae en su rango: `SocketBindDeny=udp:51820` en `coturn.service.d/<app>.conf`. Una llamada que lo ocupara no dejaría volver a levantar el túnel. La regla alcanza solo a coturn, que toma otro puerto. [systemd 257](https://www.freedesktop.org/software/systemd/man/257/systemd.resource-control.html), [comprobado](../comprobaciones/despliegue.md)
- Una credencial tiene a lo sumo 10 asignaciones, y cada una 500 000 bytes por segundo, 4 Mbit/s: `user-quota` y `max-bps` ([RFC 8656 §7.2](../fuentes/rfc/rfc8656.txt), [§21.1.7](../fuentes/rfc/rfc8656.txt) y [§21.3.1](../fuentes/rfc/rfc8656.txt)).
- coturn niega relevar hacia cada bloque que los registros de direcciones de uso especial de IANA, [IPv4](../fuentes/iana/iana-ipv4-special-registry.csv) e [IPv6](../fuentes/iana/iana-ipv6-special-registry.csv), marcan como no alcanzable globalmente, y hacia 6to4, `2002::/16`, que el registro marca como alcanzable: TURN no sirve de puente a la red interna ni a un túnel. Las direcciones sin especificar, `0.0.0.0` y `::`, no van en `denied-peer-ip`, porque coturn las lee como cualquier dirección: la primera queda dentro de `0.0.0.0/8`, y la segunda coturn la niega por sí mismo ([RFC 8656 §21.1.4](../fuentes/rfc/rfc8656.txt) y [§21.4](../fuentes/rfc/rfc8656.txt)).
- `no-multicast-peers` niega las direcciones de multicast ([RFC 8656 §21.1.4](../fuentes/rfc/rfc8656.txt)).
- Una asignación dura a lo sumo una hora sin refrescarse, el `max-allocate-lifetime` de coturn por defecto ([RFC 8656 §7.2](../fuentes/rfc/rfc8656.txt)). [coturn 4.6.1](https://raw.githubusercontent.com/coturn/coturn/4.6.1/examples/etc/turnserver.conf)
- `turn.nft` descarta lo que llega al 3478 desde Teredo, `2001::/32`, o 6to4, `2002::/16`: coturn acepta una petición desde un túnel ([RFC 8656 §21.4](../fuentes/rfc/rfc8656.txt)).

## Desinstalar

- `sudo python3 uninstall.py <app> database|app|machine` deshace lo que dejan los demás programas, y cada nivel incluye al anterior. Con `--dry-run` imprime lo que haría, sin hacerlo.
- `database` detiene el servidor, sus workers y sus timers, y borra la base, sus tres roles, sus credenciales `<app>/database_url` y `<app>-migrate/`, su línea de `pg_hba.conf` y de `pg_ident.conf`, `/var/lib/<app>/files/` y el dump. `install.py` los vuelve a crear.
- `app` borra además cada unidad, sitio, credencial, cuenta y carpeta de la app, y la base de sus estadísticas.
- `machine` borra además el swap, uv, GoatCounter, los archivos que `install.py` escribe para toda la máquina y ningún paquete trae, y el túnel del journal. Los paquetes quedan, con lo que `install.py` sobrescribió en ellos, como el `Caddyfile` o `nftables.conf`: dejar la máquina como la entrega el proveedor es reinstalarla desde su panel.
- Ningún nivel toca la cuenta que administra, sus llaves ni `00-<app>.conf`, y `root` sigue bloqueado: son la entrada a la máquina.

## Estadísticas

- Las estadísticas son las de la landing: cuántas veces se pidió cada página y cada descarga de `/downloads/`, de dónde llegó la visita y con qué campaña (`utm_source` y `utm_campaign`). Lo que hacen las cuentas en la web, el panel y las apps sale de la base del producto, no de las estadísticas.
- Se cuenta en el servidor, con GoatCounter, desde el registro de Caddy: la página no lleva ningún script, nada se guarda en el dispositivo y nadie recibe un identificador. Así no recaba datos personales, y no pide una advertencia ni un consentimiento.
- El registro no lleva la dirección de quien pide la página: el filtro de Caddy borra `remote_ip`, `remote_port` y `client_ip`, las cabeceras que pueden traerla, `X-Forwarded-For`, `Forwarded` y `X-Real-Ip`, y `Cookie` y `Authorization`. Sin ella, GoatCounter no sabe el país ni junta las páginas de una misma persona: cuenta cada página que se pidió.
- Caddy registra solo las páginas de la landing, sin extensión o en `.html`, y las descargas: `log_skip` deja fuera los archivos de las páginas, `/api/*`, la web, el panel, cada PWA y `/stats/`.
- El registro va en `/var/log/<app>-stats/access.log`, no en el journal, que dura 365 días y sale a equipaggio ([Registros](#registros)). Caddy lo rota cada día y guarda uno anterior: lo que pidió alguien dura a lo sumo dos días en la máquina. Sus archivos son de `caddy` y del grupo `<app>_stats`, el de la carpeta, que los lee.
- `<app>-stats-import.service` sigue el registro con `goatcounter import -follow` y le pasa a GoatCounter cada `GET` que respondió 200, salvo los archivos estáticos y las redirecciones. Empieza por el final del registro: lo que se pidió mientras no corría, como al reiniciarlo, no se cuenta.
- GoatCounter corre en `<app>-stats.service`, con la cuenta `<app>_stats`, sobre su propia base, `<app>_stats`, en el PostgreSQL de la máquina, por `peer`. Migra su base al arrancar, así que una versión nueva de `goatcounter.py` se aplica con `install.py`.
- Guarda solo totales por hora y por día, de cada página, origen, campaña, navegador y sistema, sin las visitas una por una. Los bots van aparte, con su user agent, y no suman.
- Escucha solo en `127.0.0.1:8002`, por HTTP, bajo `/stats`, con `-base-path`. Con un solo sitio, GoatCounter lo sirve con cualquier nombre ([comprobaciones/despliegue.md](../comprobaciones/despliegue.md)).
- Su panel se abre en `<dominio>/stats/`, desde cualquier navegador, y solo con la sesión de un superadministrador: antes de cada petición, el `forward_auth` de Caddy pregunta `GET /api/stats/access` al servidor de la app ([autenticacion.md](autenticacion.md#superadministrador)), y sin un 2xx responde lo que respondió el servidor, 401 o 403, y la petición no llega a GoatCounter. Así la interfaz de administración de GoatCounter no queda en internet sin la autenticación del producto.
- El panel del producto lleva el enlace a `/stats/` ([sveltekit.md](sveltekit.md#proyecto)). Sin el panel, el superadministrador entra por la web y abre `/stats/`. Desde la máquina, con un túnel de `ssh`, el panel también responde en `http://localhost:8002/stats/`.
- El tablero de GoatCounter es público para quien llega a él, que ya pasó por Caddy: el superadministrador lo ve sin otra contraseña. Los ajustes y el borrado piden además la del usuario del panel de GoatCounter.
- GoatCounter manda su propia `Content-Security-Policy`, con `script-src 'self'` y sin scripts en línea, que se suma al `frame-ancestors 'none'` de Caddy: lo que muestra viene de peticiones de cualquiera, como el origen o la ruta, y comparte el origen con el panel del producto.
- La primera vez, `install.py` crea el sitio, con el dominio, y el usuario del panel, `<cuenta que administra>@<dominio>`, e imprime su contraseña, que se cambia en el panel. Deja la retención en 760 días, 25 meses, lo que se recoge en el origen y el navegador, que no llevan la dirección de nadie, y el tablero público.
- Después, la retención, lo que se recoge y lo que se borra se cambian en el panel, e `install.py` no los toca: si los escribiera también, no se sabría de dónde salió un valor.
- El import entra con una llave de la API de GoatCounter que solo cuenta, cifrada en `/etc/credstore.encrypted/<app>-stats/api_key`. `install.py` la crea de nuevo en cada corrida: una base que trae un respaldo tiene la llave de otra. GoatCounter la toma solo de la variable `GOATCOUNTER_API_KEY`: la unidad la carga como credencial y el proceso la pone en la variable, que no queda en la unidad.
- El dump de la base de las estadísticas lo hace `<app>-stats-dump.service`, en `/var/lib/<app>-stats-dump/`, y `<app>-backup.service.d/stats.conf` lo suma al respaldo ([Respaldos](#respaldos)). Se restaura con `<app>-stats.service` y `<app>-stats-import.service` detenidos, con `pg_restore --clean --if-exists --single-transaction`, como `<app>_stats`, sobre la base que crea `install.py`, y después se le devuelve a la fila del import la llave que ya tiene su unidad. Lo hace `database.py restore`.
- Sin landing, con `--without landing`, no hay estadísticas: `install.py` apaga y borra sus unidades y su llave, y su base, su cuenta y su registro quedan hasta `uninstall.py app`.
- Si la landing tiene aviso de privacidad, lo dice ([sveltekit.md](sveltekit.md#proyecto)).

## Firewall

Estándar: NIST SP 800-41 Rev. 1, [*Guidelines on Firewalls and Firewall Policy*](../fuentes/nist/sp800-41r1.txt).

- El firewall es el nftables de Debian 13, con `/etc/nftables.conf`, que `install.py` instala y carga. Incluye `/etc/nftables.d/*.nft`, donde una pieza que la app puede no tener agrega sus reglas.
- Entran el 22 y el 80 por TCP, y el 443 por TCP y por UDP, el del HTTP/3 de Caddy. Con TURN entran también los puertos de «Coturn»; con `--mail`, el 25 por TCP, el de «Correo», y con `--central`, el 51820 por UDP, el del túnel de «Registros», y el 19532 por TCP solo desde ese túnel.
- Lo que sale no se filtra: la app habla con dominios de terceros, cuyas direcciones cambian.
- De ICMPv6 entra lo que el [RFC 4890 §4.4.1 y §4.4.2](https://www.rfc-editor.org/rfc/rfc4890.txt) no deja descartar, y de ICMPv4, el tipo 3 y el ping, como en IPv6: la máquina no tiene una red interna que esconder.
- Si el proveedor filtra además con un firewall propio, fuera de la máquina, ese firewall deja entrar todo: filtra solo el de la máquina ([NIST SP 800-41 §3.4](../fuentes/nist/sp800-41r1.txt), [ADR-0315](../adr/0315-el-firewall-del-proveedor-deja-entrar-todo-y-filtra-solo-el-de-la-maquina.md)).
- Lo que entra se descarta salvo lo que deja entrar esta sección, con las mismas reglas en IPv4 y en IPv6 ([NIST SP 800-41 §4](../fuentes/nist/sp800-41r1.txt), [§4.1.2](../fuentes/nist/sp800-41r1.txt) y [§4.1.3](../fuentes/nist/sp800-41r1.txt)).
- Entran solo TCP, UDP e ICMP ([NIST SP 800-41 §4.1](../fuentes/nist/sp800-41r1.txt)).
- De ICMP entran solo los tipos que nombra esta sección ([NIST SP 800-41 §4.1.4](../fuentes/nist/sp800-41r1.txt)).
- Fuera del loopback no entra nada con origen o destino en `0.0.0.0/8`, `127.0.0.0/8`, `169.254.0.0/16` ni `::1` ([NIST SP 800-41 §4.1.1](../fuentes/nist/sp800-41r1.txt) y [§4.1.2](../fuentes/nist/sp800-41r1.txt)).
- Nada pasa por la máquina hacia otra red ([NIST SP 800-41 §4](../fuentes/nist/sp800-41r1.txt)).
- La máquina no responde nombres en su red: `install.py` apaga LLMNR y mDNS de systemd-resolved con `/etc/systemd/resolved.conf.d/00-<app>.conf`, `LLMNR=no` y `MulticastDNS=no` ([resolved.conf](../fuentes/systemd/resolved.conf.xml)), y lo reinicia si corre; el de Debian 13 escucha LLMNR en todas las interfaces ([comprobaciones/despliegue.md](../comprobaciones/despliegue.md)). Si la imagen del proveedor trae avahi-daemon, que responde mDNS, lo deshabilita y lo detiene, y `uninstall.py` no lo vuelve a habilitar. El firewall ya los descarta: así tampoco escuchan ([ADR-0313](../adr/0313-la-maquina-no-responde-llmnr-ni-mdns.md)).

## Máquina

- Una máquina sin IPv4 propia, detrás del NAT del proveedor, sigue además [nat.md](nat.md).
- Cada programa sale de los paquetes de Debian, salvo Caddy y los que Debian 13 no trae, uv y GoatCounter: `postgresql`, `postgresql-17-postgis-3` si la app usa PostGIS, `valkey-server`, `restic`, `sudo`, `python3`, `nftables`, `unattended-upgrades`, `systemd-timesyncd` y `ca-certificates`, con el que `deploy.py` comprueba el certificado de GitHub; `coturn` si usa TURN, `postfix` y `ssl-cert` con `--mail`, `systemd-journal-remote` y `wireguard-tools` si envía su journal con `--logs` o recibe el de las demás con `--central`, `openjdk-21-jre-headless` si tiene una pieza en Java ([java.md](java.md)), y `chromium-headless-shell` si tiene una tarea que maneja un navegador ([fastapi.md](fastapi.md#tareas)).
- `caddy` sale de su repositorio APT: recibe cada petición de internet, el de Debian 13 es el 2.6.2, de 2022, y Debian da a sus paquetes en Go un soporte de seguridad limitado, con los arreglos en sus actualizaciones menores. [Debian 13, *Go- and Rust-based packages*](https://www.debian.org/releases/trixie/release-notes/issues.en.html#go-and-rust-based-packages)
- Antes de instalar, `packages.py` escribe en apt el repositorio de Caddy, `caddy.sources`, con su llave, `caddy.asc`, y la serie de [stack.md](../stack.md#despliegue), en `caddy.pref`: apt no instala otra serie ni el `caddy` de Debian, y sin la serie falla.
- `unattended-upgrades` instala también cada versión de Caddy de esa serie, por el origen de su repositorio en `/etc/apt/apt.conf.d/51caddy-upgrades`: sin él, Caddy queda en la versión que se instaló. Una serie nueva espera a que la fije stack.md.
- `sudo python3 packages.py` instala esos paquetes antes de `install.py`, con las mismas `--extension`, `--turn`, `--mail`, `--central` y `--logs` que recibe `install.py`, y con `--java` y `--browser` si el código tiene una pieza en Java o una tarea de `BROWSER_TIMERS`: `deploy.py` no instala paquetes, y no despliega una versión que pide uno que falta. `packages.py --list` los nombra sin instalarlos, en cualquier sistema: quien despliega ve qué instala antes de entrar a la máquina. `--all` vale por todas las opciones: con `--list`, nombra todo lo que `packages.py` puede instalar.
- `sudo python3 swap.py` crea `/swapfile` con lo que le falta al swap para llegar a la memoria, como pide «Valkey», y lo agrega a `/etc/fstab`. Un `/swapfile` que no alcanza lo vuelve a crear, y con tanto swap como memoria no cambia nada.
- La máquina llega a `install.py` con los paquetes de `packages.py`, el swap de `swap.py` y, con landing, GoatCounter, e `install.py` falla si faltan, o si Caddy no es de la serie de `caddy.pref`.
- `systemd-timesyncd` sincroniza la hora, e `install.py` falla si no está habilitado: las credenciales temporales de TURN, las sesiones y las fechas del journal dependen del reloj. `systemd-timesyncd` choca con cualquier otro paquete de hora, como `chrony`, y lo reemplaza.
- Un programa que Debian 13 no trae sale del release de GitHub de la versión de [stack.md](../stack.md), y su programa de Canone lo instala en `/usr/local/bin/` y falla sin instalar nada si el archivo no tiene el SHA-256 que fija para el procesador, `x86_64` o `aarch64`: sin la suma, el archivo que se instala es el que entregue quien controla la descarga.
- `sudo python3 uv.py` instala uv. Lo corre quien prepara la máquina, antes del primer `deploy.py`, y otra vez cuando cambia la versión: `deploy.py` crea el entorno de cada versión con `uv sync`, y otra versión de uv falla por el `required-version` del `pyproject.toml`.
- `sudo python3 goatcounter.py` instala GoatCounter, el de [Estadísticas](#estadísticas). Lo corre quien prepara una máquina con landing, antes de `install.py`, y otra vez cuando cambia la versión, y después `install.py`, que reinicia sus unidades.
- `unattended-upgrades` instala solo, cada día, las actualizaciones de Debian 13, y `install.py` lo enciende con `/etc/apt/apt.conf.d/20auto-upgrades`: una actualización de seguridad que espera a alguien deja la máquina expuesta mientras tanto.
- Un kernel nuevo corre solo después de reiniciar, y `unattended-upgrades` reinicia la máquina a las 04:00, en la hora de la máquina, cuando una actualización lo pide, con `Automatic-Reboot` y `Automatic-Reboot-Time` en `/etc/apt/apt.conf.d/52automatic-reboot`. El gancho del kernel de `unattended-upgrades` lo pide con `/var/run/reboot-required`. La app cae alrededor de un minuto y corta las llamadas y el respaldo en curso, y el siguiente respaldo corre igual.

## PostgreSQL

- `install.py` crea la base `<app>`, el rol `<app>` del servidor y el rol `<app>_owner`, dueño de la base. Ninguno es superusuario: las migraciones y la purga no saltan los permisos ni salen de la base.
- La base se crea desde `template0`, en UTF-8, con la colación ICU `es`, la del idioma base de [transversal.md](transversal.md#idiomas), y `C.UTF-8` como locale de libc, sin heredar el de la máquina.
- Cada rol entra por el socket con `peer`, sin contraseña, desde la cuenta de su nombre: el servidor con `<app>`, y las migraciones, la purga y el volcado con `<app>_owner`. Una cuenta entra solo como su rol, y ningún rol tiene contraseña.
- `install.py` crea además `<app>_read`, que lee todo lo que crea `<app>_owner`, salvo `event_log` ([fastapi.md](fastapi.md#registro-de-eventos)), y no cambia nada. La cuenta que administra entra solo como `<app>_read`, por `peer` con un mapa de `pg_ident.conf`, también por un túnel de `ssh` al socket: PostgreSQL ve la cuenta con la que `sshd` abre el túnel. Así se exploran los datos sin `sudo` y sin poder cambiarlos.
- `install.py` escribe la `database_url` del servidor en `<app>/`, y la del dueño en `<app>-migrate/`.
- `install.py` crea como `postgres` las extensiones que recibe con `--extension`: una extensión que no es *trusted*, como PostGIS, pide un superusuario.
- `install.py --development` deja la marca `/etc/<app>/development`, y sin `--development` la borra: una máquina que pasa a producción se instala otra vez sin la bandera.
- `database.py empty` corre solo en una máquina con la marca. Detiene `<app>.service` y sus workers, borra la base y `/var/lib/<app>/files/`, cuyos archivos apuntan a filas que dejan de existir, y crea la base otra vez como `install.py`, con las extensiones que creó `postgres`. La deja vacía y sin migrar: al juntar las migraciones, la versión activa todavía tiene el historial viejo, y migrarla dejaría en `alembic_version` una revisión que la versión nueva no conoce.
- `database.py migrate` corre las migraciones y los seeders de la versión activa con `<app>-migrate@<versión>` y arranca el servidor. `database.py seed` los corre sin tocar el servidor, y `seed --mock` corre los datos de ejemplo de [fastapi.md](fastapi.md#seeders) con `<app>-mock@<versión>`, solo en una máquina con la marca. La unidad corre con la cuenta del servidor y su `StateDirectory=`: los datos de ejemplo son filas y archivos como los que escribe la app, y el dueño del esquema no puede escribir la carpeta de los archivos.
- `database.py restore <tar>` reemplaza la base, los archivos de los usuarios y las estadísticas con los de un respaldo ([Respaldos](#respaldos)). Corre también en producción, y lo que entró después del respaldo se pierde.

## Procesos

Estándares: [systemd.exec](../fuentes/systemd/systemd.exec.xml) de systemd y el [*WebSocket Security Cheat Sheet*](../fuentes/owasp/WebSocket_Security.md) de OWASP.

- Las unidades son las de `plantilla/infra/`, que `sudo python3 install.py <app> <dominio> <memoria>` instala con el nombre y el dominio de la app. `--without landing` quita las de las [Estadísticas](#estadísticas), que solo tiene una app con landing.
- `install.py` instala siempre las plantillas `<app>-task@`, `<app>-browser@`, `<app>-worker@` y `<app>-java@` y el timer del barrido, que solos no corren. `deploy.py` habilita los de la versión que activa, con lo que declara en `release.json` ([Versiones](#versiones)), y deshabilita los demás: una versión nombra tareas y piezas, y nunca trae una unidad.
- Cada pieza en Java de [java.md](java.md) corre en `<app>-java@<pieza>.service`.
- La unidad de una pieza en Java corre `java -jar /srv/<app>/current/<pieza>/<pieza>.jar` con `DynamicUser=`: la pieza no guarda estado ni tiene credenciales, y una cuenta fija sería una cuenta más que mantener.
- Esa unidad solo alcanza loopback, con `IPAddressDeny=any` e `IPAddressAllow=localhost`: una pieza comprometida no llama a otra máquina.
- Esa unidad lleva el aislamiento de las demás salvo `MemoryDenyWriteExecute=`: con él, la JVM no arranca, porque su JIT escribe el código que corre.
- Esa unidad lleva `SuccessExitStatus=143`: la JVM termina con 128 más SIGTERM cuando systemd la detiene, y sin eso la unidad queda `failed` en cada despliegue.
- `deploy.py` reinicia cada pieza en Java antes que el servidor, en cada versión y al volver a la anterior: el servidor nunca llama a una pieza de otra versión.
- `install.py` escribe con la umask 022, sea cual sea la de quien despliega: cada servicio lee su configuración con su propia cuenta, y con la 077 Valkey no lee la suya y no arranca. Lo secreto lleva sus propios permisos, como `logs.conf` con 600 y `turnserver.conf` con 640.
- El servidor arranca con `uvicorn app.main:app`, no con `fastapi run`, que no le pasa a Uvicorn las opciones de WebSocket. [fastapi-cli 0.0.32](https://raw.githubusercontent.com/fastapi/fastapi-cli/0.0.32/src/fastapi_cli/cli.py)
- `--port` es 8000 en todo producto: la máquina no aloja otro servidor.
- Caddy le llega al servidor por loopback: nadie salta los límites de Caddy, y Uvicorn cree las cabeceras `X-Forwarded-*` solo de loopback, su valor por defecto. [Uvicorn 0.54.0](https://raw.githubusercontent.com/encode/uvicorn/0.54.0/docs/settings.md)
- Uvicorn manda un ping cada 20 s y cierra la conexión que no responde en 20 s, sus valores por defecto, salvo la que tiene datos sin entregar, que sigue abierta ([fastapi.md](fastapi.md#websocket)). [Uvicorn 0.54.0](https://raw.githubusercontent.com/encode/uvicorn/0.54.0/docs/settings.md)
- `install.py` falla si `<app>` pasa de 22 caracteres o no cumple el nombre de una cuenta: `<app>-receiver` suma 9.
- `/run/<app>-receiver/` la crea `tmpfiles.d`: la escribe la cuenta de la receptora, que entra por `ssh`, y no una unidad.
- El timer del barrido de archivos de [fastapi.md](fastapi.md#archivos) corre `python -m app.tasks sweep` cada día.
- El timer de la purga de `event_log` de [fastapi.md](fastapi.md#registro-de-eventos) corre `python -m app.tasks purge` cada día. Su unidad corre con la cuenta `<app>_owner` y carga además `app_database_url` desde `<app>-migrate/`, como la de las migraciones.
- Otra tarea de [fastapi.md](fastapi.md#tareas) corre en `<app>-task@<tarea>.service`, con la cuenta del servidor, y su timer, con el calendario de `TIMERS`, que va en `<app>-task@<tarea>.timer.d/calendar.conf`. `deploy.py` no despliega una con unidad propia, como `purge`, ni con un calendario que systemd no lee.
- Una tarea que maneja un navegador, de [fastapi.md](fastapi.md#tareas), corre igual en `<app>-browser@<tarea>.service`, con el calendario de `BROWSER_TIMERS` en `<app>-browser@<tarea>.timer.d/calendar.conf`. Una tarea va en uno solo de `TIMERS`, `BROWSER_TIMERS` y `WORKERS`.
- Esa unidad lleva el aislamiento de `<app>-task@` salvo `MemoryDenyWriteExecute=`: el JIT de V8, en Chromium y en el Node de Playwright, escribe el código que corre. Permite además `setpriority`, `pkey_alloc` y `capset`, que Chromium llama al arrancar: sin una de ellas no abre la página.
- Chromium corre sin su propio sandbox, que pide crear espacios de nombres: Playwright lo lanza con `--no-sandbox`, y lo aísla su unidad.
- Una vuelta de esa unidad termina a la hora, con `TimeoutStartSec=1h`: un navegador colgado retendría el timer, y systemd no arranca otra vuelta mientras una corre. En una unidad `oneshot`, `RuntimeMaxSec=` no corta nada. [systemd 257](https://raw.githubusercontent.com/systemd/systemd/v257.13/man/systemd.service.xml)
- Una tarea de `COMMANDS` de [fastapi.md](fastapi.md#tareas) se corre a mano con la cuenta y las credenciales del servidor, y su salida vuelve a la terminal: `sudo systemd-run --pipe --wait --quiet --collect -p User=<app> -p Group=<app> -p WorkingDirectory=/srv/<app>/current/server -p LoadCredentialEncrypted=app:/etc/credstore.encrypted/<app> /srv/<app>/current/server/.venv/bin/python -m app.tasks <tarea> <argumento>`.
- Un worker de [fastapi.md](fastapi.md#tareas) corre en `<app>-worker@<tarea>.service`, con la cuenta y las credenciales del servidor.
- `deploy.py` reinicia cada worker antes que el servidor, en cada versión y al volver a la anterior.
- La unidad de un worker lleva `Restart=on-failure`.
- Cada unidad queda con una exposición de 2.0 o menos en `systemd-analyze security`.
- Cada unidad activa toda opción de *Sandboxing* que no le impide funcionar ([systemd.exec, *Sandboxing*](../fuentes/systemd/systemd.exec.xml)).
- Cada unidad lleva `ProtectSystem=strict` y `ProtectProc=invisible` ([systemd.exec, *Sandboxing*](../fuentes/systemd/systemd.exec.xml) y [*Paths*](../fuentes/systemd/systemd.exec.xml)).
- Cada unidad filtra sus llamadas al sistema con una lista permitida que parte de `@system-service`, y solo con la arquitectura nativa ([systemd.exec, *System Call Filtering*](../fuentes/systemd/systemd.exec.xml)).
- Cada unidad que corre Python de la app permite además `mbind`, del grupo `@resources`: el OpenBLAS de numpy la llama al importarse, y una llamada negada mata el proceso con `SIGSYS`. [numpy 2.5.4](https://raw.githubusercontent.com/numpy/numpy/v2.5.4/pyproject.toml)
- Las cuentas de la app las crea `systemd-sysusers` desde el `sysusers.conf` de `plantilla/infra/`, que `install.py` instala antes de arrancar las unidades ([systemd.exec, *User/Group Identity*](../fuentes/systemd/systemd.exec.xml)).
- Un mensaje de WebSocket tiene a lo sumo 64 KiB: `--ws-max-size 65536` ([WebSocket Security, *Input Validation*](../fuentes/owasp/WebSocket_Security.md) y [*Denial-of-Service Protection*](../fuentes/owasp/WebSocket_Security.md)).
- El WebSocket no usa `permessage-deflate`: `--ws-per-message-deflate false` ([WebSocket Security, *WebSocket Protocol Configuration*](../fuentes/owasp/WebSocket_Security.md)).
- Uvicorn cierra con ping y pong la conexión WebSocket que se cayó ([WebSocket Security, *Denial-of-Service Protection*](../fuentes/owasp/WebSocket_Security.md)).
- El nombre de cada cuenta, como `<app>-receiver`, tiene a lo sumo 31 caracteres, solo letras ASCII, dígitos, `_` y `-`, y empieza por una letra o por `_` ([systemd.exec, *User/Group Identity*](../fuentes/systemd/systemd.exec.xml)).
- Ninguna cuenta fija usa el rango 61184–65519, el de las cuentas dinámicas ([systemd.exec, *User/Group Identity*](../fuentes/systemd/systemd.exec.xml)).
- La unidad del respaldo, con `DynamicUser=`, no deja archivos de su cuenta fuera de su `CacheDirectory=` ([systemd.exec, *User/Group Identity*](../fuentes/systemd/systemd.exec.xml)).
- Cada carpeta que una unidad escribe es su `StateDirectory=` o su `CacheDirectory=` ([systemd.exec, *Sandboxing*](../fuentes/systemd/systemd.exec.xml)).
- `KeyringMode=` queda en `private`, su valor por defecto en un servicio ([systemd.exec, *Process Properties*](../fuentes/systemd/systemd.exec.xml)).

## Registros

- journald guarda en disco: `Storage=persistent` en `/etc/systemd/journald.conf.d/00-<app>.conf`. Con `auto`, el valor por defecto, guarda en memoria si falta `/var/log/journal`, sin avisar.
- `install.py` reinicia journald solo si cambió su archivo, y `uninstall.py` solo si lo borra: journald lee su configuración solo al arrancar, y systemd rechaza un sexto arranque en diez segundos, el límite por defecto de `DefaultStartLimitBurst=` y `DefaultStartLimitIntervalSec=`.
- El journal guarda a lo sumo 365 días, como `event_log` en [fastapi.md](fastapi.md#registro-de-eventos): también guarda direcciones IP de personas, como las que registra `sshd`. Son `MaxRetentionSec=365day` y `MaxFileSec=1day`: journald borra un archivo entero cuando su primera entrada pasa la retención, y con el mes de `MaxFileSec=` por defecto una entrada se borraría hasta un mes antes o un mes después.
- journald borra antes si el journal llega a `SystemMaxUse=`, que queda en su valor por defecto: el 10 % del disco, y a lo sumo 4G. La copia que vale es la de equipaggio, y un límite mayor le quitaría disco a la app. Lo que no salió todavía se pierde si el túnel sigue caído hasta llenar ese límite.
- PostgreSQL escribe en el journal, con `log_destination = 'syslog'` en `/etc/postgresql/17/main/conf.d/<app>.conf`, y su registro sale de la máquina con el resto. Con una carga extrema, syslog descarta mensajes en vez de frenar a PostgreSQL. Lo que escribe al arrancar, antes de leer la configuración, sigue en `/var/log/postgresql/`.
- Con `install.py --logs <host:puerto> --logs-key <llave> --logs-ip <dirección>`, el journal sale al registro central de equipaggio: `wg-quick@logs` abre un túnel de WireGuard con `/etc/wireguard/logs.conf`, y `systemd-journal-upload` envía a `http://10.77.0.1:19532`, el extremo de equipaggio. La dirección es una constante del túnel; la de la máquina, `--logs-ip`, la da equipaggio. Sin `--logs` no sale: la máquina de equipaggio se instala igual y no se envía a sí misma.
- Detectar que una máquina dejó de enviar le toca a equipaggio, por la hora de la última entrada que recibió de ella: cada máquina escribe en el journal al menos una vez por día, con el timer de la purga de `event_log`.
- Una máquina que envía no se reinstala sin `--logs`: `install.py` falla si existe `/etc/wireguard/logs.conf`, porque equipaggio ya registró la llave de su túnel. Para dejar de enviar, se apagan `wg-quick@logs` y `systemd-journal-upload` y se borra ese archivo.
- Equipaggio reconoce cada máquina por la llave de su túnel: el `systemd-journal-remote` de Debian 13 no verifica certificados de cliente, porque está compilado sin GnuTLS.
- `install.py` genera la llave privada del túnel la primera vez, la conserva en `logs.conf`, con permisos 600, e imprime la pública para registrarla en equipaggio. Con esa llave solo se agregan entradas: no se lee ni se borra lo que ya se envió.
- `systemd-journal-upload` reintenta sin límite, con `StartLimitIntervalSec=0` en `systemd-journal-upload.service.d/<app>.conf`: la unidad de Debian deja de reintentar después de cinco fallos rápidos, y no vuelve a enviar aunque equipaggio responda de nuevo.
- Solo la máquina de equipaggio recibe: `install.py --central` levanta el otro extremo del túnel, `wg-quick@central`, con `/etc/wireguard/central.conf`, en `10.77.0.1/24` y el 51820 por UDP. Genera su llave privada la primera vez, la conserva con permisos 600 e imprime la pública, la `--logs-key` de cada máquina que envía. `--central` no va con `--logs`: la máquina de equipaggio no se envía a sí misma.
- Una máquina que recibe no se reinstala sin `--central`: `install.py` falla si existe `/etc/wireguard/central.conf`, porque cada máquina que envía tiene su llave pública.
- `systemd-journal-remote` escucha solo en `10.77.0.1:19532`, con `FreeBind=yes`, porque la interfaz puede no existir cuando arranca su socket, y por HTTP: el túnel cifra y reconoce cada máquina por su llave, y el de Debian 13 no tiene GnuTLS. Guarda el journal de cada máquina en `/var/log/journal/remote/remote-<su dirección>.journal`, con `--split-mode=host`. Son los drop-ins `<app>.conf` de `systemd-journal-remote.socket.d/` y de `systemd-journal-remote.service.d/`.
- La copia también dura 365 días, cortada por día ([ADR-0318](../adr/0318-la-copia-del-journal-se-corta-en-una-carpeta-por-dia.md)): el receptor escribe el mismo archivo de cada máquina mientras ella sigue enviando, y `journalctl --vacuum-time=` solo borra archivos archivados, así que nunca la borraría. Cada día a las 00:00 UTC, `<app>-journal-days.timer` corre `/usr/local/lib/<app>/journal-days`, que para el receptor, mueve `/var/log/journal/remote/` a `/var/log/journal/remote-days/<fecha UTC del corte>/` y lo vuelve a arrancar: su `LogsDirectory=` crea la carpeta de nuevo con la siguiente máquina que envía, y los uploaders reintentan mientras tanto. Después borra cada carpeta cortada hace 365 días o más: su entrada más nueva ya tiene 365 días, como journald borra un archivo entero en cada máquina. Un segundo corte el mismo día no hace nada, y una carpeta que no se llama como una fecha se queda. La copia entera se lee con `journalctl --directory=` en cada carpeta, o con `--file=` y un patrón.
- La app escribe los `[Peer]` de las máquinas en `/var/lib/<app>/peers/peers.conf`, la carpeta hermana de su `StateDirectory=`, que `sweep` no toca: un borrador y después un cambio de nombre. Solo el servidor la escribe, con `ReadWritePaths=` en `<app>.service.d/central.conf`, y la crea `/etc/tmpfiles.d/<app>-central.conf`, de la cuenta de la app y con permisos 750.
- `<app>-peers.path` arranca `<app>-peers.service` cada vez que la app deja `peers.conf` en esa carpeta (el archivo y no la carpeta: el borrador no lo arranca), y `wg-quick@central` lo arranca cada vez que levanta la interfaz: los `[Peer]` viven solo en ella. El servicio corre como `root` `/usr/local/lib/<app>/peers`, que toma solo secciones `[Peer]` con una llave y una dirección `/32` del túnel, falla con cualquier otra línea sin cambiar la interfaz, y las aplica una por una con `wg set`: la app no cambia la interfaz ni su llave. No pasa por un archivo de `wg syncconf`, porque el perfil de AppArmor de `wg`, como lo trae Ubuntu 26.04, solo lo deja leer en `/etc/wireguard/`. El servicio no tiene límite de arranques, con `StartLimitIntervalSec=0`, y vuelve a leer el archivo si cambió mientras lo aplicaba, porque systemd no arranca de nuevo un servicio que todavía está arrancando: una ráfaga de escrituras no deja los `[Peer]` sin aplicar.

## Respaldos

Estándares: [*Backup and Restore*](../fuentes/postgresql/backup.sgml) de PostgreSQL y NIST IR 7966, [*Security of Interactive and Automated Access Management Using Secure Shell (SSH)*](../fuentes/nist/ir7966.txt).

- Los archivos de los usuarios viven en la máquina, en `/var/lib/<app>/files/`, y el respaldo los cubre junto con la base.
- El respaldo lleva el dump, `/var/lib/<app>/files/` y, con landing, el dump de las estadísticas ([Estadísticas](#estadísticas)), y sale de la máquina con `restic`, cifrado, hacia una receptora con `rest-server`. El código no va: está en los releases.
- La receptora pide el respaldo con `plantilla/receiver/`: abre `rest-server` en su puerto 8001 y un túnel `ssh -R` al 8001 del servidor, espera el resultado y cierra los dos.
- `rest-server` corre con `--append-only` y sin contraseña, y solo escucha en el loopback de la receptora: el servidor agrega respaldos, pero no borra ni reescribe los que hay, y restic los cifra.
- `backup.sh` y `backup.ps1` fallan si la receptora no tiene el rest-server y el restic de [stack.md](../stack.md#despliegue).
- La receptora guarda la contraseña del repositorio en un archivo que solo lee su cuenta, y `backup.sh` y `backup.ps1` lo reciben: el servidor solo agrega, y la receptora poda y revisa su copia.
- `backup.sh` y `backup.ps1` reciben además la llave y el puerto de `ssh`. Sin llave, `ssh` usa las suyas, y sin puerto, el 22. No preguntan nada: fallan con un servidor que no está en `known_hosts` o una llave con frase de paso sin agente.
- `backup.sh` y `backup.ps1` fallan si otro programa de la receptora escucha en el 8001: el respaldo le llegaría a él.
- Después de cada respaldo bueno, la receptora quita los locks del repositorio, con `restic unlock --remove-all`: el servidor ya terminó, y un respaldo cortado deja el suyo.
- Después, la receptora olvida lo que pasó la retención, con `restic forget --group-by= --keep-within-daily 7d --keep-within-weekly 1m --keep-within-monthly 1y --prune`: un respaldo por día de la última semana, uno por semana del último mes y uno por mes del último año.
- Después de olvidar, la receptora corre `restic check --read-data-subset 5%`, que revisa la estructura del repositorio y lee el 5 % de los datos, elegido al azar.
- `install.py --receiver <llave>` agrega la llave pública de una receptora a `/etc/<app>/receivers`. Vuelto a correr solo agrega, y se retira borrando su línea.
- La llave de la receptora es solo suya, y no la de una cuenta: solo pide un respaldo.
- La llave de la receptora no se limita por dirección: la receptora puede estar detrás de una IP dinámica, y su llave solo pide un respaldo.
- El comando comprueba el túnel antes de pedir el respaldo, y el respaldo se corta a las 4 h: un respaldo sin receptora no queda colgado.
- El primer respaldo crea el repositorio.
- Cada respaldo bueno cambia la fecha de `/var/lib/<app>/last-backup`, y el journal guarda cada corrida.
- El dump y `restic` son unidades distintas: `restic` solo puede leer, con `CAP_DAC_READ_SEARCH`.
- El dump no lleva los roles ni las extensiones: los crea `install.py`, y el dueño, que restaura, no puede crear una extensión que no es *trusted*.
- Se restaura en una máquina instalada con `install.py` y las mismas `--extension`. La receptora saca el respaldo en un tar, con `restic dump --archive tar --target <tar> <respaldo> /`, lo copia con `scp` a la carpeta de la cuenta que administra, y ahí corre `sudo <app>-database restore <tar>`. El tar no va cifrado: se borra de las dos máquinas al terminar. Así el servidor no necesita la contraseña del respaldo ni otro túnel.
- `database.py restore` restaura en otra base, `<app>_restored`, mientras el servidor sigue corriendo. Después detiene el servidor, sus workers y los timers, cambia los nombres de las dos bases y de las dos carpetas de archivos, y corre las migraciones y los seeders de la versión activa. Si algo falla antes de que `GET /api/health` responda, vuelve a poner lo que había y arranca otra vez.
- Un respaldo con migraciones que la versión activa no conoce no se restaura: primero se despliega una versión que las tenga.
- Una extensión que creó una migración se crea otra vez con `<app>_owner`, y las de `install.py`, con `postgres`.
- Si la máquina se apaga en medio del cambio, `<app>_previous` y `files-previous` son lo que había, y `database.py restore` falla sin tocarlos hasta que alguien los devuelva a su lugar o los borre.
- El respaldo de la base es un `pg_dump` en formato custom, que corre antes de cada respaldo: `pg_restore` puede restaurar solo una parte ([Backup and Restore, *Handling Large Databases*](../fuentes/postgresql/backup.sgml)).
- `<app>_owner` restaura el dump con `pg_restore --single-transaction` sobre la base que creó `install.py`: la restauración queda entera o no queda ([Backup and Restore, *Restoring the Dump*](../fuentes/postgresql/backup.sgml)).
- El dump corre como `<app>_owner`, dueño de cada tabla: `pg_dump` tiene que leer todas las que respalda ([Backup and Restore, *SQL Dump*](../fuentes/postgresql/backup.sgml)).
- Antes de restaurar existen los roles que tienen objetos o permisos en la base: los crea `install.py` ([Backup and Restore, *Restoring the Dump*](../fuentes/postgresql/backup.sgml)).
- Después de restaurar corre `ANALYZE` ([Backup and Restore, *Restoring the Dump*](../fuentes/postgresql/backup.sgml)).
- La receptora entra con la cuenta `<app>-receiver`, solo con una llave de `/etc/<app>/receivers`, un archivo de `root`, y solo corre el comando que pide el respaldo, sin terminal ni otro túnel que el del 8001: una llave robada solo pide un respaldo ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).

## SSH

Estándar: NIST IR 7966, [*Security of Interactive and Automated Access Management Using Secure Shell (SSH)*](../fuentes/nist/ir7966.txt).

- Esta configuración va en `/etc/ssh/sshd_config.d/00-<app>.conf`, que se lee antes que los archivos del proveedor, como `50-cloud-init.conf`: `sshd` se queda con el primer valor de cada opción. [OpenSSH 10.0](https://raw.githubusercontent.com/openssh/openssh-portable/V_10_0_P1/sshd_config.5)
- Una máquina nueva del proveedor puede aceptar solo la contraseña de `root`. Quien la prepara entra una vez con ella y corre `python3 authorize.py '<llave pública>'` como `root`, que agrega la llave a su `authorized_keys` una sola vez, con modos 700 y 600, y no escribe nada si la línea no es una llave. Desde ahí `packages.py`, `swap.py` e `install.py` entran con la llave.
- `install.py` crea la cuenta con `--admin`, en el grupo `sudo`, con las llaves de `--key` y la contraseña que pide al crearla. La primera vez corre como `root`, que entra con lo que da el proveedor; después, con `sudo` desde la cuenta, y `--admin` y `--key` solo agregan llaves.
- `sudo` pide la contraseña de la cuenta: una llave robada no da `root`.
- La cuenta nace con dos llaves: la de la computadora de quien administra y una guardada fuera de ella. Perder la computadora no deja fuera.
- Los cifrados, los MAC y los intercambios de llaves son los que OpenSSH 10.0 trae por defecto, aunque NIST no apruebe algunos, como ChaCha20-Poly1305: OpenSSH retira los que se debilitan en sus versiones, y una lista propia quedaría atrás.
- `install.py` bloquea la contraseña de `root`: la consola web del proveedor, que no pasa por `sshd`, recibe la cuenta y su contraseña.
- `install.py` falla si la máquina no tiene `sudo`, si una llave no es válida, si la cuenta queda sin llaves, si no recibe `--admin` y no lo lanza `sudo` desde una cuenta con llave, o si la cuenta es `<app>`, `<app>_owner` o `<app>-receiver`: `systemd-sysusers` conserva una cuenta que ya existe, y la app correría con una cuenta del grupo `sudo`.
- La cuenta que administra abre túneles locales, como el que lleva al socket de PostgreSQL de «PostgreSQL»: OpenSSH no abre uno hacia un socket si no abre también los de TCP. [OpenSSH 10.0](https://raw.githubusercontent.com/openssh/openssh-portable/V_10_0_P1/session.c)
- `sshd` solo acepta llaves ([NIST IR 7966 §3.4](../fuentes/nist/ir7966.txt) y [§5.1.1](../fuentes/nist/ir7966.txt)).
- `root` no entra: se entra con la cuenta que administra la máquina y `sudo` ([NIST IR 7966 §5.1.1](../fuentes/nist/ir7966.txt)).
- Las llaves de una cuenta viven en `/etc/ssh/authorized_keys/<cuenta>`, un archivo de `root` que la cuenta no puede cambiar, y `sshd` no las busca en otro lugar ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- Una llave es Ed25519, ECDSA o RSA de 2048 bits o más, la de `--key`, la de `--signer` y la de `--receiver`, e `install.py` falla con otra ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- Una llave se reemplaza a más tardar a los 2 años: `--key` agrega la nueva, y la vieja se retira borrando su línea ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- Una sesión sin tráfico, o una conexión sin canales, se cierra a los 30 minutos, salvo la sesión de la receptora, que espera su respaldo sin tráfico ([NIST IR 7966 §5.1.1](../fuentes/nist/ir7966.txt)).
- Una llave privada no se copia a otra computadora: cada computadora tiene la suya ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- Solo entran la cuenta que administra y la receptora: ninguna otra cuenta tiene llaves ([NIST IR 7966 §5.1.1](../fuentes/nist/ir7966.txt)).
- Ninguna cuenta redirige el agente ni X11, ni abre túneles, salvo los locales de la cuenta que administra y el de la receptora de «Respaldos» ([NIST IR 7966 §5.1.1](../fuentes/nist/ir7966.txt)).
- `sshd` acepta del cliente solo las variables de idioma y de color, `LANG`, `LC_*`, `COLORTERM` y `NO_COLOR`, las del `sshd_config` de Debian ([NIST IR 7966 §5.1.1](../fuentes/nist/ir7966.txt)).
- `sshd` registra la huella de la llave de cada entrada ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- La llave de quien administra está protegida con una frase de paso ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- Una llave que pudo filtrarse se reemplaza en el momento ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).
- Ninguna cuenta de la máquina guarda una llave para entrar a otra máquina ([NIST IR 7966 §5.1.2](../fuentes/nist/ir7966.txt)).

## Valkey

Estándares: de Valkey, [*Administration*](../fuentes/valkey/admin.md) y [*Security*](../fuentes/valkey/security.md).

- El almacén en memoria de todas las piezas es Valkey.
- La instancia `valkey-server` del paquete queda apagada.
- `install.py` escribe en `<app>/` la `valkey_url` del socket de la app, `unix:///run/valkey-<app>/valkey-server.sock`.
- La política es `noeviction`, el valor por defecto: al llenarse, una escritura falla en vez de borrar un código o un contador. [Valkey 8.1.1](https://raw.githubusercontent.com/valkey-io/valkey/8.1.1/valkey.conf)
- Transparent Huge Pages no se apaga en la máquina: `disable-thp yes`, el valor por defecto de Valkey 8.1, las apaga solo para su proceso, sin cambiar los demás. [Valkey 8.1.1](https://raw.githubusercontent.com/valkey-io/valkey/8.1.1/valkey.conf)
- El ajuste del kernel que pide Valkey va en `/etc/sysctl.d/valkey.conf`: Debian 13 ya no lee `/etc/sysctl.conf`. [Debian 13](https://www.debian.org/releases/trixie/release-notes/issues.en.html)
- La app tiene su instancia, `valkey-server@<app>`, sin TCP y con el socket `/run/valkey-<app>/valkey-server.sock`, que solo abre el grupo de la app: el resto de los procesos de la máquina no lee sus claves ([Security, *Security model*](../fuentes/valkey/security.md) y [*Network security*](../fuentes/valkey/security.md)).
- La máquina tiene al menos tanto swap como memoria, e `install.py` falla si tiene menos ([Administration, *Memory*](../fuentes/valkey/admin.md)).
- El kernel corre con `vm.overcommit_memory = 1` ([Administration, *Linux*](../fuentes/valkey/admin.md)).
- Cada instancia tiene un `maxmemory` explícito, el que recibe `install.py`, que descuenta de la memoria libre lo que Valkey ocupa además de los datos y su fragmentación ([Administration, *Memory*](../fuentes/valkey/admin.md)).
- Valkey corre con la cuenta `valkey` del paquete, que solo usa Valkey ([Security, *Code security*](../fuentes/valkey/security.md)).

## Versiones

- Se despliega un tag `vMAJOR.MINOR.PATCH`. El CI corre en ese tag los jobs de `ci.yml`, y solo si pasan construye un artefacto con el servidor, sus catálogos compilados, el build de la web, el de cada PWA de una app de Flutter y el jar de cada pieza en Java, y lo publica en un release de GitHub. El `.sha256` del release lleva el SHA-256 de cada archivo, con los instalables.
- Lo que es igual en todo despliegue de una versión es de la versión, y lo demás es de la máquina. Lo de la máquina, como el dominio, la memoria, las llaves, los paquetes, el correo, los registros y la landing con sus estadísticas, lo recibe `install.py`. Lo de la versión lo aplica `deploy.py` ([ADR-0336](../adr/0336-lo-que-declara-una-version-viaja-en-su-release-y-lo-aplica-deploy-py.md)).
- Lo de la versión va en `release.json`, en la raíz del artefacto: las tareas de `TIMERS` y `BROWSER_TIMERS` con su calendario, los workers de `WORKERS`, si tiene el barrido, las piezas en Java, las superficies web, las PWA con su ruta, los instalables, las funciones de `permissions` y `UPLOAD_MB`. Lo escribe `scripts/release.py` en `release.yml`, que lee el repositorio y las variables `RELEASE_`, y no se escribe a mano.
- `release.json` lleva solo nombres, calendarios, rutas y números. `deploy.py` comprueba cada uno y falla con un campo que no conoce. También falla si systemd no lee un calendario, si falta Chromium o el JRE que la versión pide, o si la versión tiene landing y la máquina no, o al revés: en cada caso, sin cambiar nada.
- `deploy.py` aplica `release.json` al activar la versión, antes de reiniciar sus unidades, y recarga Caddy solo si cambió un sitio. Donde `current` vuelve a la versión anterior, vuelve lo que ella declara. Una versión que Caddy o systemd no aceptan cuenta como una que no respondió.
- `install.py` termina con `<app>-deploy --apply`, que aplica otra vez lo de la versión activa, y falla sin cambiar nada si esa versión no tiene `release.json`. Sin una versión activa, el dominio sirve solo la landing, que responde 404.
- La versión del repositorio vive en el manifiesto de cada pieza, y todas declaran la misma, `MAJOR.MINOR.PATCH`: `[project].version` de `pyproject.toml`, `version` de `package.json`, lo que va antes del `+` en `version` de `pubspec.yaml` y `versionName` de una app de Android. Los paquetes de `packages/` quedan fuera. El tag que se publica es esa versión, con la `v` delante, y el job `canone` de `ci.yml` falla en un tag que no lo es: así la versión que muestra una app es la del release que la trae.
- Quien crea el tag sube antes, en un commit, la versión de todas las piezas y el número de build de cada app ([transversal.md](transversal.md#distribución)), y el tag señala ese commit. Una pieza de Python sube la suya con `uv version <versión> --no-sync`, que también la escribe en `uv.lock`.
- El release es un borrador hasta que tiene el `.sha256`: un job que falla no deja publicado un release a medias.
- Cada versión queda en `/srv/<app>/releases/<versión>/`, y el enlace `/srv/<app>/current` apunta a la activa. Los datos quedan fuera de las versiones, en `/var/lib/<app>/`.
- El artefacto no lleva el entorno del servidor: cada versión lo crea en la máquina con `uv sync --locked --no-dev --no-editable --compile-bytecode`, con el Python 3.13 de Debian 13. Las unidades no pueden escribir en el entorno, por `ProtectSystem=strict`, así que sin el bytecode compilado cada proceso vuelve a compilar cada módulo que importa. La app va sin modo editable, dentro del entorno, para que su código también quede compilado. [uv 0.13](https://docs.astral.sh/uv/guides/integration/docker/#compiling-bytecode)
- `releases/` guarda las cinco versiones más recientes y la activa: las demás siguen en sus releases de GitHub.
- `deploy.py` con una versión que `releases/` guarda la vuelve a activar sin instalarla, si sus heads de Alembic son los de la activa: así se vuelve atrás ante una versión mala. Si no lo son, falla: su código correría sobre un esquema que no conoce. Baja otra vez del release los instalables de esa versión, con el `.sha256` firmado, porque al publicarlos salen de su carpeta. La versión activa no se vuelve a instalar.
- El `.sha256` del release se firma fuera de GitHub con `ssh-keygen -Y sign`, y el servidor solo instala el artefacto y los instalables que ese `.sha256` nombra, si lo firma una llave de `/etc/<app>/allowed_signers`: una cuenta de GitHub comprometida después de la firma no alcanza para desplegar otro archivo ni una versión anterior.
- `install.py --signer` agrega cada llave que firma a `allowed_signers`, solo para el espacio de nombres `deploy`, el que firma y comprueba `deploy.py`. Una máquina nueva necesita dos: la de la computadora de quien firma y una guardada fuera de ella. Perder la computadora no impide desplegar. Después, `--signer` solo agrega llaves, y una llave se retira borrando su línea.
- `<app>-deploy`, el `deploy.py` que instala `install.py`, instala un tag en el servidor y se lanza por `ssh`, no desde el CI. `install.py` lo instala con el dueño del repositorio en GitHub que recibe con `--owner`, y con `--private`, el script baja el release con el token de `<app>-deploy/`. Reinicia `<app>.service` y las unidades de [Procesos](#procesos) que corren la versión activa.
- Las migraciones y los seeders corren en la unidad `<app>-migrate@<versión>.service`, con `python -m app.tasks migrate` y las credenciales del servidor, porque `alembic/env.py` lee `Settings`, salvo `database_url`, que es la del rol dueño del esquema. El rol del servidor no tiene DDL: un error o una inyección en la app no cambian el esquema.
- Una versión trae migraciones si sus heads de Alembic no son los de la activa, o si no hay una activa.
- Si la versión trae migraciones, el servidor y sus workers se detienen antes de migrar: el código anterior no corre sobre la base migrada. Si una migración o un seeder falla, la versión se borra y vuelve la anterior, porque `app.tasks migrate` aplica todas las migraciones y los seeders en una sola transacción.
- Si `GET /api/health` de la versión nueva no responde 204 en 30 intentos, uno por segundo, `current` vuelve a la anterior solo si no hubo migraciones: el código anterior no corre sobre la base migrada. Una versión nueva que vuelve así se borra, y el mismo tag se puede volver a desplegar. Antes de reiniciar cada unidad, `deploy.py` limpia su cuenta de arranques con `systemctl reset-failed`: systemd rechaza el sexto en diez segundos, y una versión que muere al arrancar los gasta todos.
- En un repositorio privado, el release se baja con un token de GitHub de solo lectura, cifrado con `systemd-creds`.
- Caddy sirve el build de cada superficie web, `web/`, `panel/` y `landing/`, y el de cada PWA de una app de Flutter, `<pieza>/`, desde `current/<pieza>/`. La PWA de SvelteKit es `web/`. Una pieza sin `index.html` sirve `200.html` también en su raíz. Una página prerenderizada es `<página>.html` o `<página>/index.html`: una carpeta sin `index.html`, como la del `__data.json` de una página con datos, no es una página. Una pieza sin `200.html` responde a una ruta que no existe con su `404.html` y un 404, con las mismas cabeceras.
- El CI construye del mismo tag los instalables de `desktop/` de cada sistema en que publica el repositorio ([transversal.md](transversal.md#distribución)), y los adjunta al release como `desktop-<sistema>.<ext>`: `desktop-linux.bin`, `desktop-windows.exe` y `desktop-macos.dmg`. Caddy los sirve con ese nombre, igual en cada versión, desde `/srv/<app>/downloads/`, fuera de `releases/`: la landing enlaza siempre al mismo nombre.
- Con `PLAY_<PIEZA>` en `true`, el CI sube a la pista interna de Google Play la versión de cada app de `mobile/` del mismo tag, con `scripts/play.py`, y adjunta al release, como `<pieza>.apk`, el APK universal que Play genera de ella ([transversal.md](transversal.md#distribución)). Caddy lo sirve con ese nombre desde `/srv/<app>/downloads/`, como los instalables de `desktop/`. La versión pasa a producción en Play Console.
- Con `PLAY_<PIEZA>` en `false`, el CI adjunta al release el APK que compila con la llave de subida, como `<pieza>.apk`, que Caddy sirve igual, y el AAB, como `<pieza>.aab`, que se sube a mano en Play Console.
- El CI sube a App Store Connect la versión de iOS de cada app de `mobile/` del mismo tag, y queda en TestFlight. La versión pasa a la App Store en App Store Connect.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Versiones | «Con `PLAY_<PIEZA>` en `true`» | `scripts/play.py` igual al de la plantilla | [scripts/verificar.py](../scripts/verificar.py) |
| Versiones | «La versión del repositorio» | Todas las piezas declaran la misma versión, y el tag que se publica es esa versión | [scripts/verificar.py](../scripts/verificar.py), con `--tag` en el job `canone` de `ci.yml` |
| Procesos | «La unidad de una pieza», «Esa unidad solo alcanza», «Cada unidad queda» | Que una pieza en Java arranca con su jar, responde en loopback, solo alcanza localhost, se detiene sin fallar y queda con una exposición de 2.0 o menos | Una pieza de prueba en el systemd de Debian 13, con [scripts/infra/java.sh](../scripts/infra/java.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Procesos | «`install.py` instala siempre», «`deploy.py` reinicia cada pieza» | Que `deploy.py` habilita la unidad de una pieza en Java que declara la versión, la reinicia y la deshabilita con una versión sin ella, y que `uninstall.py` la borra | [scripts/infra/java.sh](../scripts/infra/java.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Caddy | «Cada superficie», «Sin `landing`», «Cada app de `mobile/`», «Caddy pone las cabeceras», «Caddy corta el cuerpo», «Un servidor con un recurso», «Una petición», «Cada archivo de una pieza», «`/api/*` lleva `Cache-Control: no-store`», «La landing lleva `X-Robots-Tag: index, follow`», «`Permissions-Policy` nombra», «Toda respuesta» | Que el dominio sirve cada pieza en su ruta con las cabeceras de *Security Headers*, la `Permissions-Policy` que escribe `deploy.py`, sin `Server`, `X-Powered-By`, `Cross-Origin-Embedder-Policy` ni las que la parte desaconseja, y su HTML con su charset; que `/web` y `/panel` llevan a su ruta; que solo la landing se indexa, también en `/api/*`; que una pieza sin `index.html` sirve `200.html`; que una página con datos se sirve aunque tenga su carpeta, y que una pieza sin `200.html` responde con su `404.html` y un 404; que cada archivo de una pieza y de `/downloads/` lleva `no-cache`, y uno que existe en `_app/immutable/`, un año con `immutable`; que `/api/*` lleva las mismas cabeceras y `no-store` si el servidor no puso otro `Cache-Control`; que un cuerpo que pasa su límite recibe 413 y no llega entero al servidor, y que `--upload` sube solo el de `multipart/form-data`; que `/downloads/` sirve los instalables; que el registro de la landing lleva sus páginas y las descargas, sin `/api/*`, la web, el panel ni los archivos de las páginas, y sin la dirección del visitante, `Cookie` ni `Authorization`; que `/stats/` llega a GoatCounter solo con la sesión de un superadministrador, responde 401 sin sesión y 403 con otra, y no entra en el registro; que cada app de `mobile/` lleva de `/downloads/<nombre>` a su APK, y la única también de `/downloads/`; que sin landing `/` lleva a `/web/`, o a `/panel/` sin web, y que una ruta que ninguna pieza sirve responde 404 | El `Caddyfile` y los sitios en el Caddy que instala `packages.py`, con certificados propios de Caddy, un servidor en el 8000 que registra lo que le llega y responde `/api/stats/access` como el de la plantilla, y otro en el 8002 en lugar de GoatCounter, con [scripts/infra/caddy.sh](../scripts/infra/caddy.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Versiones | «`install.py --signer`», «`install.py` termina» | Que una máquina nueva necesita dos `--signer`, que cada llave firma solo para `deploy` y que después solo se agregan; que `install.py` falla sin `systemd-timesyncd` habilitado, sin `ca-certificates` o con un Caddy de otra serie; que apt lee el reinicio automático de las 04:00; que el sitio de Caddy importa solo las piezas de la versión activa, que un sitio de la app que dejó una corrida anterior se borra y Caddy arranca aunque ese sitio lo hubiera detenido, que el sitio lleva la ruta de cada PWA y la de descarga de cada app, y sin landing lleva `/` a la web, o al panel sin web; que el barrido corre solo si la versión lo tiene, y que `install.py` falla con una versión activa sin `release.json`; que `credentials.py` cifra cada campo en su carpeta y con el nombre que carga su unidad, escribe solo lo que recibe y no escribe nada si una línea está mal; que Valkey no abre TCP, que su socket solo lo abre el grupo de la app, que tiene su `maxmemory` con `noeviction` y `vm.overcommit_memory = 1`, y que la instancia del paquete queda apagada; que `root` no tiene contraseña y una cuenta de la app no puede ser la que administra; que `install.py` falla con un `<app>` que no da nombres de cuenta válidos; que systemd-resolved queda sin LLMNR ni mDNS; y que las llaves de la cuenta quedan en un archivo de `root` y una llave débil falla | `install.py` en un Debian 13 con systemd, arrancado con `systemd-nspawn`, con [scripts/infra/install.sh](../scripts/infra/install.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Máquina | «Antes de instalar», «`unattended-upgrades` instala también», «`sudo python3 packages.py`» | Que `packages.py --list` nombra los paquetes de cada opción sin instalarlos, que `--all` nombra los de todas, y que sin `--list` los instala, con Caddy de su repositorio, en la serie de `caddy.pref`, y su origen en `unattended-upgrades` | `packages.py` en el apt de Debian 13, con [scripts/infra/packages.sh](../scripts/infra/packages.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Máquina | «`sudo python3 swap.py`» | Que `swap.py` deja tanto swap como memoria con un `/swapfile` de `root` y modo 600, que lo anota una sola vez en `/etc/fstab`, que vuelto a correr no cambia nada y que rehace un `/swapfile` que no alcanza | `swap.py` en el runner de GitHub, que tiene menos swap que memoria, con [scripts/infra/swap.sh](../scripts/infra/swap.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Máquina | «Un programa que Debian» | Que `goatcounter.py` instala en `/usr/local/bin`, de `root`, la versión de GoatCounter de stack.md, también sobre sí misma, y que un archivo que no tiene su SHA-256 no instala nada y deja el GoatCounter que había | `goatcounter.py` en el Python de Debian 13, con el archivo de GitHub y el mismo archivo con un byte más servido desde la máquina, con [scripts/infra/goatcounter.sh](../scripts/infra/goatcounter.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Máquina | «Un programa que Debian», «`sudo python3 uv.py`» | Que `uv.py` instala en `/usr/local/bin`, de `root`, la versión de uv que pide cada `pyproject.toml` de la plantilla, también sobre sí misma, y que un archivo que no tiene su SHA-256 no instala nada y deja el uv que había | `uv.py` en el Python de Debian 13, con el archivo de GitHub y el mismo archivo con un byte más servido desde la máquina, con [scripts/infra/uv.sh](../scripts/infra/uv.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Versiones | «`deploy.py` aplica», «`releases/` guarda las cinco», «`deploy.py` con una versión», «El `.sha256` del release se firma», «Las migraciones», «Si la versión», «Si `GET /api/health`», «En un repositorio» | Que `deploy.py` migra y publica la primera versión, con las credenciales de `credentials.py`, que los timers de la purga y el barrido son diarios y sus unidades terminan bien sobre esa versión, que cada versión aplica lo que declara su `release.json`, sus tareas, sus workers, su subida y sus funciones del navegador, que la siguiente lo cambia, que vuelve al volver atrás, si la nueva no arranca o si Caddy no acepta sus sitios, y que `install.py` lo deja como estaba, que no cambia nada una versión que declara lo que `deploy.py` no acepta o lo que falta en la máquina, que una tarea corre con la cuenta del servidor, que un worker corre sus vueltas con la cuenta del servidor, una vuelta que falla va al log en una línea con su trace-id y no lo termina, `deploy.py` lo reinicia, y al detenerlo termina su vuelta y sale con 0, que no vuelve a instalar la versión activa, vuelve a la anterior y borra la nueva si no responde y no trae migraciones, borra la versión cuya migración falla, vuelve a activar una versión guardada con sus instalables solo si sus heads son los de la activa, no instala nada firmado por una llave ajena ni con el `.sha256` de otra versión, conserva las cinco versiones más recientes, y que en un repositorio privado despliega solo con `--private` y su token, que no sigue la redirección de una descarga a otro host; que `database.py empty` falla sin la marca de `--development` y con ella deja la base vacía, con las extensiones de `install.py`, y sin los archivos, que `migrate` vuelve a migrar la versión activa, que cada despliegue corre los seeders y un seeder que falla deshace las migraciones y deja la versión anterior, que `seed --mock` corre solo con la marca, y que la cuenta que administra lee como `<app>_read`, también por un túnel al socket, y no cambia nada | El `deploy.py` y el `database.py` que instala `install.py`, con los releases servidos desde la misma máquina en vez de GitHub, sus descargas redirigidas a otro host, y los paquetes del servidor en la caché de uv, con [scripts/infra/deploy.sh](../scripts/infra/deploy.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Respaldos | «La receptora pide», «`rest-server` corre», «`backup.sh` y `backup.ps1` reciben además», «`install.py --receiver <llave>` agrega», «Después de cada respaldo», «Después, la receptora», «Después de olvidar», «El comando comprueba», «Se restaura en una máquina», «`<app>_owner` restaura» | Que sin túnel no arranca un respaldo, que la receptora guarda el dump, los archivos y el dump de las estadísticas y el servidor no los borra, que `install.py` agrega la llave de cada receptora una sola vez, que una entra con su llave propia y otro puerto, que esa llave no abre una terminal ni otro túnel, que un respaldo cortado mientras tiene su lock no frena el siguiente, que un respaldo que llega a su límite falla, que `database.py restore` devuelve el tar que saca la receptora sobre la base que crea `install.py`, en una máquina sin versión, que la receptora conserva un respaldo por día y olvida uno de más de un año, y que su revisión falla si a su copia le falta un pack | `plantilla/receiver/backup.sh` desde otro namespace de red, con el rest-server de [stack.md](../stack.md#despliegue) y el límite reducido de 4 h a 5 s, con [scripts/infra/backup.sh](../scripts/infra/backup.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Respaldos | «`database.py restore` restaura», «Un respaldo con migraciones», «Una extensión que creó», «Si la máquina se apaga» | Que `database.py restore` devuelve la base, los archivos y las estadísticas de un respaldo, con sus dueños y sus permisos, y deja andando los mismos timers, que migra un respaldo más viejo que la versión activa, que con un archivo que no es un respaldo entero no detiene el servidor, y que con migraciones que la versión activa no conoce, o con lo que dejó una restauración cortada, deja lo que había | El `database.py` que instala `install.py`, sobre una versión en línea, con [scripts/infra/deploy.sh](../scripts/infra/deploy.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Desinstalar | «deshace lo que dejan los demás programas», «`database` detiene», «`app` borra además», «`machine` borra», «Ningún nivel» | Que `uninstall.py --dry-run` no cambia nada; que `database` borra la base, sus roles, sus credenciales y su línea de `pg_hba.conf` y deja lo demás de la app; que `app` borra cada unidad, sitio, credencial, cuenta y carpeta de la app, y la base de sus estadísticas; que `machine` borra uv, GoatCounter y los archivos de `install.py` para la máquina, deja los paquetes y lo que `install.py` sobrescribió en ellos, y que `install.py` vuelve a instalar la app sobre ella; y que cada nivel deja la cuenta que administra, sus llaves, `00-<app>.conf` y `root` bloqueado | `uninstall.py` en un Debian 13 arrancado por `systemd-nspawn`, después de `install.py`, con [scripts/infra/uninstall.sh](../scripts/infra/uninstall.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Estadísticas | «`<app>-stats-import.service` sigue», «Guarda solo totales», «Escucha solo en `127.0.0.1:8002`», «La primera vez», «El import entra», «El dump de la base», «Sin landing, con `--without landing`» | Que con landing GoatCounter cuenta las páginas y las descargas del registro de Caddy, y no los archivos de las páginas, los errores, otro método ni los bots; que guarda solo totales, sin visitas ni país; que sigue contando después de que el registro rota; que la primera corrida de `install.py` imprime la contraseña del panel, que responde en loopback bajo `/stats`, muestra el tablero sin ella y la pide para los ajustes, y las siguientes conservan los ajustes del panel y le dan al import una llave nueva; que el respaldo lleva su dump y `pg_restore --clean` lo trae de vuelta; que sin landing se van sus unidades y quedan sus datos; y que `uninstall.py app` borra su base, su cuenta y su registro | `install.py` en un Debian 13 arrancado por `systemd-nspawn`, con GoatCounter de `goatcounter.py` y el registro escrito como lo escribe Caddy, con [scripts/infra/stats.sh](../scripts/infra/stats.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| SSH | «Una máquina nueva» | Que `authorize.py` agrega la llave a `/root/.ssh/authorized_keys` una sola vez, con modos 700 y 600, conserva las que había y no escribe nada si la línea no es una llave | `authorize.py` en el OpenSSH y el Python de Debian 13, con [scripts/infra/authorize.sh](../scripts/infra/authorize.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| SSH | «Esta configuración» | `00-<app>.conf` y `<app>-receiver.conf` que lee `sshd` | `sshd -t` en el OpenSSH de Debian 13, en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| SSH | «`sshd` solo acepta», «`root` no entra», «Las llaves de una cuenta», «Una sesión sin tráfico», «Ninguna cuenta redirige» | Solo llaves y sin `root`, aunque un archivo del proveedor permita contraseñas; las llaves en `/etc/ssh/authorized_keys/`; sin redirecciones salvo los túneles locales; el cierre a los 30 minutos, y la receptora con su llave, su comando, su túnel y sin cierre de su sesión | `sshd -T` con un `50-cloud-init.conf` que las permite, en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| PostgreSQL | «`install.py` crea la base», «La base se crea» | Los roles de «PostgreSQL», la colación ICU `es` de la base, y que el dump del dueño se restaura en una sola transacción en la base que crea `install.py` | Las cuentas de `sysusers.conf`, `create_database` de `database.py` y el `pg_dump` de la unidad, en el PostgreSQL y el PostGIS de Debian 13, en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Procesos | «Cada unidad que corre» | Que numpy importa con el filtro de llamadas de cada unidad que corre la app, y no sin su excepción de `mbind` | Python con el filtro de cada unidad, por `systemd-run`, con [scripts/infra/seccomp.sh](../scripts/infra/seccomp.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Procesos | «Una tarea que maneja», «Esa unidad lleva el aislamiento de `<app>-task@`», «Una vuelta de esa» | Que `deploy.py` habilita el timer de una tarea de `BROWSER_TIMERS` en su calendario y no acepta la versión sin `chromium-headless-shell`; que su vuelta termina a la hora; que la tarea abre una página en el Chromium de Debian con Playwright, como la cuenta del servidor, y que sin cada excepción de su filtro, o con `MemoryDenyWriteExecute=`, no la abre; y que una versión sin ella le quita el timer y `uninstall.py` borra la unidad | [scripts/infra/browser.sh](../scripts/infra/browser.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Procesos | «Cada unidad queda» | Exposición de cada unidad | `systemd-analyze security --offline=yes --threshold=20 <unidad>`, en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Firewall | «Entran el 22», «Lo que sale no se filtra», «Fuera del loopback» | Los puertos que entran, que no entra un origen de enlace local, `169.254.0.0/16`, ni una petición de TURN desde un túnel, y que lo que sale no se filtra, de «Firewall» | `nftables.conf` cargado en el nftables de Debian 13, solo, con `turn.nft`, con `mail.nft` y con `central.nft`, con conexiones desde otro namespace de red, en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Registros | «Solo la máquina», «`systemd-journal-remote` escucha», «La copia también», «`<app>-peers.path` arranca» | Que `install.py --central` falla con `--logs`; levanta el extremo del túnel con su llave, que una segunda corrida conserva, y el receptor solo en `10.77.0.1:19532`; aplica los `[Peer]` que escribe la cuenta de la app cada vez que los escribe y cada vez que sube la interfaz, y no aplica un archivo con otra línea o una dirección fuera del túnel; que el journal de una máquina llega por el túnel, a través del firewall, al archivo de su dirección; que sin `--central` falla en una máquina que recibe, que cada día la copia se corta en la carpeta de su fecha, lo que llega después va a una nueva y se borran los días de 365 o más; y que `uninstall.py machine` lo borra | `install.py` en un Debian 13 con systemd, arrancado con `systemd-nspawn`, con la máquina que envía en otro namespace de red, con [scripts/infra/central.sh](../scripts/infra/central.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Correo | «Postfix se presenta», «Postfix avisa», «Postfix no convierte», «Postfix acepta», «Postfix ofrece», «Postfix le pasa cada mensaje», «`install.py` genera» | Que `install.py --mail` falla con un host que no es un nombre, y `--mail-domain` sin `--mail`; que Postfix recibe de afuera, con STARTTLS, solo el correo para su host y para el dominio de `--mail-domain`, y se lo pasa a la app con `X-Original-To` y su secreto; que entrega sin cambiarlo lo que la app le pasa en `127.0.0.1:25` y le manda a la app el aviso de cada resultado, también si el servidor del destinatario anuncia DSN, y que sin sus dos opciones pasa el pedido del aviso, no avisa y convierte el cuerpo; que acepta el correo más grande de la API, pasado su límite por defecto, y rechaza uno mayor que `message_size_limit`; que con la app caída guarda el mensaje y lo entrega cuando vuelve; que una segunda corrida conserva el secreto, y que sin `--mail` cierra el 25 y borra el programa | `install.py` en un Debian 13 con systemd, arrancado con `systemd-nspawn`, con el servidor del destinatario en otro namespace de red y una app que registra lo que recibe, con [scripts/infra/mail.sh](../scripts/infra/mail.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Coturn | «coturn niega» | Que coturn releva hacia internet, y no hacia una red privada o loopback, con otro secreto ni pasada la cuota, y que `denied-peer-ip` sigue los registros de IANA y niega 6to4 | `turnserver.conf` en el coturn de Debian 13, con `turnutils_uclient` desde otro namespace de red, y [scripts/infra/peers.py](../scripts/infra/peers.py), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Registros | «el journal sale» | Que el journal llega al registro central por el túnel de la plantilla, en el archivo de la dirección de su llave, y que otra llave con la misma dirección no llega | `logs.conf` y `journal-upload.conf` con el `systemd-journal-upload` y el WireGuard de Debian 13, desde otro namespace de red, con [scripts/infra/logs.sh](../scripts/infra/logs.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Registros | «el journal sale», «`install.py` genera», «`systemd-journal-upload` reintenta» | Que `install.py --logs` exige sus tres banderas juntas, envía el journal y el registro de PostgreSQL por el túnel, conserva la llave, falla sin `--logs` en una máquina que envía e instala aunque quien despliega tenga la umask 077; que el uploader reintenta sin quedar en `failed`; y que journald borra una entrada a más tardar un archivo después de su retención | `install.py` en un Debian 13 con systemd, arrancado con `systemd-nspawn` y con la umask 077, con un extremo en otro namespace de red y la retención reducida a 20 s con archivos de 5 s, con [scripts/infra/install-logs.sh](../scripts/infra/install-logs.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Coturn | «En una máquina» | Que detrás de un NAT dos clientes se alcanzan solo con el `external-ip` de `install.py --turn-ip` | `turnserver.conf` en el coturn de Debian 13, detrás de un NAT de nftables, con la dirección privada que da `private_ip` de `install.py`, en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
