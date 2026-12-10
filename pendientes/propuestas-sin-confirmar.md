# Las propuestas sin confirmar de los ADR

Tema pendiente: lo que un ADR deja en propuesta, sin que el desarrollador lo haya confirmado.

## Estado (verificado 2026-11-25)

| ADR | Lo que sigue en propuesta |
| :--- | :--- |
| [0008](../adr/0008-un-sobre-unico-de-evento-y-el-catalogo-es-del-repositorio.md) | La mitad del punto 6: que ninguna API escribe en una bitácora |
| [0037](../adr/0037-la-uri-de-cada-tipo-de-problema-sirve-su-documentacion-bajo-api.md) | Punto 4: la ruta que documenta cada tipo de problema vive en `routers/problems.py`, fuera del esquema de OpenAPI |
| [0048](../adr/0048-una-app-flutter-usa-riverpod-go-router-dio-y-freezed.md) | Entero, en estado «Propuesta»: Riverpod, go_router, Dio y Freezed. `stack.md` ya fija Riverpod, go_router y Freezed, y `http` en lugar de Dio |
| [0049](../adr/0049-la-ubicacion-en-segundo-plano-de-una-app-flutter-usa-geolocator-y-native-geofence.md) | Entero, en estado «Propuesta»: la ubicación en segundo plano con geolocator y native_geofence, que `stack.md` no tiene |
| [0059](../adr/0059-un-recurso-que-crea-el-usuario-se-crea-por-put-y-es-un-contrato-de-transversal.md) | Punto 2: un recurso que crea el usuario se crea por `PUT /<recurso>/{id}`, con un uuid v4 del cliente |
| [0088](../adr/0088-gradle-agp-y-kotlin-tienen-una-sola-version-en-android-y-flutter.md) | Puntos 3 y 4: el `gradle-wrapper.properties` canónico, y que `verificar.py` lo compare y compruebe AGP y Kotlin |
| [0089](../adr/0089-playwright-tiene-una-sola-version-exacta-en-todos-los-repositorios.md) | Puntos 2 a 4: Playwright exacto en todo `package.json`, la regla en «Pruebas» de `sveltekit.md`, y que `verificar.py` lo compruebe |
| [0131](../adr/0131-los-paquetes-de-la-maquina-los-instala-packages-py.md) | Puntos 2 a 5: `packages.py` instala los paquetes de la máquina, sus opciones, `--list` y su prueba en CI |
| [0133](../adr/0133-la-autenticacion-tiene-su-pagina-y-el-servidor-comprueba-aparte-lo-que-sus-bibliotecas-no-miran.md) | Punto 6: el servidor no pide extensiones de WebAuthn |
| [0147](../adr/0147-una-pieza-en-java-corre-en-su-unidad-con-el-jre-de-debian.md) | Puntos 5, 6 y 8: `DynamicUser=`, `dependencies.txt` con el SHA-256 de cada jar, y `SuccessExitStatus=143` |
| [0161](../adr/0161-cada-regla-queda-en-una-sola-pagina-y-plugins-deja-de-ser-una-carpeta-de-primer-nivel.md) | Punto 8, en lo que quita `plugins` de las carpetas que acepta `verificar.py` |
| [0162](../adr/0162-una-pagina-escribe-decisiones-y-no-como-funciona-su-tecnologia.md) | Puntos 5 y 6: la segunda condición de «Qué entra en una página», y que el README diga que Canone escribe decisiones |
| [0169](../adr/0169-el-stack-suma-los-paquetes-que-sus-paginas-ya-pedian-y-el-servidor-declara-uvicorn.md) | Puntos 4, 6 y 10: `loadStripe` de `@stripe/stripe-js/pure`, los textos de Flutter en ARB, y el `.mo` de Flet compilado en CI |
| [0172](../adr/0172-una-tarea-que-maneja-chromium-corre-en-su-instancia-de-browser.md) | Puntos 4 y 5: una vuelta de una tarea con navegador termina a la hora, y la tarea se declara en `BROWSER_TIMERS` |
| [0180](../adr/0180-cada-plataforma-se-escribe-como-si-hubiera-cuenta-y-cada-repositorio-elige-donde-publica.md) | Puntos 6 y 7: `apple.py` instala en el runner el certificado y el perfil, y Flutter firma Release a mano |
| [0199](../adr/0199-fastapi-cada-fila-detecta-lo-que-promete-y-el-servidor-reconecta-compara-los-server-default-y-limita-cada-subida.md) | Punto 4: `migrate`, `mock` y los seeders pasan de `tasks.py` a `database.py` |
| [0209](../adr/0209-un-estado-que-el-colorscheme-no-tiene-lleva-un-custom-color-de-material.md) | Punto 7: `brand/tokens/` de la plantilla trae `success` y `warning` |
| [0251](../adr/0251-lo-que-corre-mas-seguido-que-cada-minuto-es-un-worker-en-su-unidad.md) | Puntos 6 a 8: `install.py --worker` arranca el worker si hay una versión activa, los workers se detienen con el servidor antes de migrar y en `database.py empty`, y la unidad lleva `Restart=on-failure` |
| [0255](../adr/0255-la-maquina-de-equipaggio-entrega-el-correo-con-postfix-y-le-pasa-a-la-app-lo-que-recibe.md) | Puntos 4 a 7: un solo host para Postfix, el envío solo por IPv4, el certificado de `ssl-cert` y la forma en que el programa le pasa el mensaje a la API |
| [0256](../adr/0256-la-maquina-de-equipaggio-recibe-el-journal-con-install-py-central-y-aplica-los-peer-de-la-app.md) | Puntos 3 a 6: la carpeta de los `[Peer]` es la hermana del `StateDirectory=` y el servidor la escribe con `ReadWritePaths=`, el programa de root que solo acepta una llave y una dirección del túnel, la unidad que vigila la carpeta y arranca con la interfaz, sin límite de arranques, y que `--central` no va con `--logs` ni falta en una máquina que recibe |

| [0257](../adr/0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propia-ruta.md) | Puntos 2 a 8: la ruta de cada PWA fijada en `release.yml`, `RELEASE_<PIEZA>_WEB`, el artefacto, `install.py --pwa`, la URL de hash, la CSP y el service worker |
| [0258](../adr/0258-una-app-de-flutter-en-la-web-usa-la-passkey-con-navigator-credentials.md) | Entero, en estado «Propuesta»: en la web, una app de Flutter usa la passkey con `navigator.credentials` y entra por `/api/auth/passkey/cookie` |
| [0259](../adr/0259-el-stack-de-flutter-suma-geolocator-clock-fake-async-y-flutter-launcher-icons.md) | Entero, en estado «Propuesta»: geolocator, clock, fake_async y flutter_launcher_icons en el bloque de Flutter de `stack.md` |
| [0260](../adr/0260-el-stack-de-sveltekit-suma-uqr-para-dibujar-un-codigo-qr.md) | Entero, en estado «Propuesta»: `uqr` en el bloque de SvelteKit de `stack.md` |
| [0276](../adr/0276-un-producto-con-tenants-los-guarda-en-tablas-compartidas-con-rls-y-el-duenio-las-cruza.md) | Entero, en estado «Propuesta»: tablas compartidas con RLS sin `FORCE`, el dueño como conexión privilegiada, `app.scope = 'platform'` para el rol de la app, las pruebas y las claves de Valkey con `tenant_id` |
| [0282](../adr/0282-una-cuenta-vincula-y-usa-solo-los-metodos-de-su-rol.md) | Puntos 2 a 4: `USER_METHODS` en `methods.py`, `authenticators.of` y `refuse`, y el fixture `every_method` de las pruebas canónicas |
| [0284](../adr/0284-un-recurso-ajeno-o-que-no-existe-responde-404-tambien-al-borrarlo.md) | Punto 4: `services/rows.py` con `of_another`, `account.passkey_of` y `sessions.session_of` |
| [0285](../adr/0285-quien-opera-el-servidor-borra-las-passkeys-de-una-cuenta-y-da-un-codigo.md) | Punto 5: `COMMANDS` de `tasks.py`, la línea de `systemd-run` y `Notice.PASSKEYS_RESET` |
| [0286](../adr/0286-las-passkeys-del-superadministrador-no-se-sincronizan.md) | Puntos 4 y 5: `authenticators.check_bound`, el control en `passkeys.check` y el nombre `device-bound-passkey-required` |

## Qué hay que decidir

Cada fila, por separado: si se confirma, su ADR dice en el estado quién la confirmó y cuándo; si no,
un ADR nuevo la reemplaza o la descarta.
