# Plantilla

Los archivos que se copian a un repositorio. No es un proyecto que corra, y **no es una lista de lo que un repositorio debe tener**: se copia solo lo de las plataformas que el producto use.

Cada archivo sale de una convención de [repositorio.md](../repositorio.md) o de una página de [plataformas/](../plataformas/), y esa página lo nombra. Un archivo **canónico** se copia sin editar y `scripts/verificar.py` comprueba que la copia no se haya separado; `scripts/copiar.py` hace la copia. Un **punto de partida** se copia y después es del repositorio. Un archivo que **se instala** no se copia al repositorio: un script de Canone lo instala en el servidor con los datos de cada app. Un archivo **en desarrollo** todavía no se copia. Un archivo **de la receptora** no se copia: la receptora de los respaldos lo corre desde Canone. Un archivo **del runner** no se copia: la máquina de un runner propio lo corre desde Canone. Un archivo **de pruebas** no se copia: la máquina de pruebas lo corre desde Canone. Un archivo **del equipo** no se copia: la PC de quien desarrolla lo corre desde Canone. Un archivo **generado** no se copia: lo escribe un script canónico del repositorio.

Un archivo canónico tiene una única versión aquí. Toda modificación se hace primero aquí y después se propaga a los repositorios que lo usan; una copia de un repositorio no sirve de origen para actualizar las demás. Lo que se instala se mantiene y se actualiza aquí, sin implementaciones paralelas en los repositorios.

Un archivo canónico de todo servidor no importa un módulo que solo tiene un servidor con cuentas: lo que necesita de las cuentas lo toma del módulo del servidor que lo usa, si está, como `getattr(tasks, "web_push", None)` en `tests/test_tasks.py`.

| Archivo | Destino | Tipo | Página |
| :--- | :--- | :--- | :--- |
| `.gitattributes` | Raíz | Canónico | [repositorio.md](../repositorio.md) |
| `.gitignore` | Raíz | Punto de partida | [repositorio.md](../repositorio.md) |
| `.github/workflows/ci.yml` | Raíz | Punto de partida: se quitan los jobs de las piezas que no hay, `PIEZA` toma el nombre de la carpeta y `PRODUCTO`, el del repositorio | [repositorio.md](../repositorio.md), [python.md](../plataformas/python.md) |
| `.github/workflows/release.yml` | Raíz | Punto de partida: se quitan los jobs y los pasos de las piezas que no hay, `PIEZA` toma el nombre de la carpeta, `PAQUETE`, el identificador de la app en Play, y `PIEZA_JAVA` y `CLASE`, la carpeta de una pieza en Java y su clase con `main` | [despliegue.md](../plataformas/despliegue.md) |
| `infra/` | El servidor | Se instala: `authorize.py`, `packages.py`, `swap.py`, `uv.py`, `goatcounter.py`, `proxies.py`, `install.py`, `credentials.py`, `deploy.py`, `database.py` y `uninstall.py` corren en el servidor e instalan las unidades, los sitios y la configuración de la carpeta, con los datos de cada app. Qué hace y qué recibe cada uno está en [despliegue.md](../plataformas/despliegue.md) | [despliegue.md](../plataformas/despliegue.md), [java.md](../plataformas/java.md), [nat.md](../plataformas/nat.md) |
| `receiver/` | La receptora de los respaldos | De la receptora: `backup.ps1` en Windows y `backup.sh` en Linux | [despliegue.md](../plataformas/despliegue.md#respaldos) |
| `runner/` | Un runner propio | Del runner: `runner.py` en Linux y `runner.ps1` en Windows | [runner.md](../plataformas/runner.md) |
| `pruebas/` | La máquina de pruebas | De pruebas: `setup.sh` | [pruebas.md](../plataformas/pruebas.md) |
| `equipo/` | La PC de quien desarrolla | Del equipo: `setup.ps1` en Windows, y `setup.sh` en NixOS, con `setup.nix` | [equipo.md](../plataformas/equipo.md) |
| `scripts/play.py` | `scripts/` | Canónico, con una app de `mobile/` | [despliegue.md](../plataformas/despliegue.md) |
| `scripts/apple.py` | `scripts/` | Canónico, con una versión de iOS o de macOS | [despliegue.md](../plataformas/despliegue.md) |
| `scripts/java.py` | `scripts/` | Canónico, con una pieza en Java | [java.md](../plataformas/java.md) |
| `scripts/services.py` | `scripts/` | Canónico, con `server/` | [repositorio.md](../repositorio.md#ci) |
| `scripts/tokens.py` | `scripts/` | Canónico, con un cliente | [transversal.md](../plataformas/transversal.md) |
| `scripts/release.py` | `scripts/` | Canónico, con `server/` y `release.yml` | [despliegue.md](../plataformas/despliegue.md#versiones) |
| `scripts/pwa.py` | `scripts/` | Canónico, con una app de Flutter publicada en la web | [flutter.md](../plataformas/flutter.md#web) |
| `brand/tokens/` | `brand/tokens/` | Punto de partida, con un cliente | [transversal.md](../plataformas/transversal.md) |
| `python/.gitignore` | Cada pieza Python | Punto de partida | [repositorio.md](../repositorio.md), [python.md](../plataformas/python.md) |
| `server/pyproject.toml` | `server/` | Punto de partida | [python.md](../plataformas/python.md), [fastapi.md](../plataformas/fastapi.md) |
| `server/alembic.ini`<br>`alembic/README`<br>`alembic/env.py`<br>`alembic/script.py.mako` | `server/` | Canónico | [fastapi.md](../plataformas/fastapi.md) |
| `server/src/app/database.py`<br>`openapi.py`<br>`store.py`<br>`tracing.py`<br>`models/base.py`<br>`models/ruff.toml`<br>`routers/problems.py`<br>`schemas/base.py`<br>`schemas/page.py`<br>`services/files.py`<br>`services/rows.py`<br>cada `__init__.py` | `server/src/app/` | Canónico | [fastapi.md](../plataformas/fastapi.md), [postgres.md](../plataformas/postgres.md) |
| `server/tests/__init__.py`<br>`test_conventions.py`<br>`test_events.py`<br>`test_files.py`<br>`test_tasks.py` | `server/tests/` | Canónico | [fastapi.md](../plataformas/fastapi.md), [postgres.md](../plataformas/postgres.md) |
| `server/`, los archivos que nombra la plantilla de cada sección de `autenticacion.md`, salvo `clients.py`, `dependencies.py`, `methods.py`, `push.py`, `services/cleanup.py`, `services/transport.py`, `tests/test_transport.py` y la migración | `server/`, en un servidor con cuentas | Canónico | [fastapi.md](../plataformas/fastapi.md), [autenticacion.md](../plataformas/autenticacion.md) |
| `server/src/app/models/contact/`<br>`routers/contact.py`<br>`schemas/contact.py`<br>`services/contact.py`<br>`server/tests/test_contact.py` | `server/`, en un servidor que adopta el contacto | Canónico | [fastapi.md](../plataformas/fastapi.md#contacto) |
| `server/src/app/models/stored.py`<br>`models/verification/`<br>`routers/verifications.py`<br>`schemas/verifications.py`<br>`services/uploads.py`<br>`services/verifications.py`<br>`server/tests/test_uploads.py`<br>`test_verifications.py` | `server/`, en un servidor que verifica quién es una persona | Canónico | [fastapi.md](../plataformas/fastapi.md#verificación) |
| `server/src/app/map_dark.json` | `server/src/app/`, en un servidor que entrega el estilo oscuro del mapa | Canónico, escrito por `scripts/mapa.py` de Canone | [transversal.md](../plataformas/transversal.md#mapas) |
| `server/src/app/colors.py` | `server/src/app/`, en un servidor con cuentas | Generado, por `scripts/tokens.py` | [transversal.md](../plataformas/transversal.md) |
| `server/` (el resto) | `server/` | Punto de partida | [fastapi.md](../plataformas/fastapi.md) |
| `qt/pyproject.toml`<br>`pysidedeploy.spec` | `desktop/` | Punto de partida | [python.md](../plataformas/python.md), [qt.md](../plataformas/qt.md) |
| `qt/src/app/api/ruff.toml`<br>`services/ruff.toml`<br>`services/language.py` | `desktop/src/app/` | Canónico | [qt.md](../plataformas/qt.md) |
| `qt/theme.py` | `desktop/src/app/` | Punto de partida | [qt.md](../plataformas/qt.md) |
| `qt/src/app/__init__.py`<br>`main.py`<br>`resources.qrc`<br>`translations/es.ts`<br>`windows/main_window.py`<br>cada `__init__.py` de `api/`, `services/`, `windows/`, `dialogs/`, `widgets/` y `models/` | `desktop/src/app/` | Punto de partida: `PRODUCTO` toma el nombre del repositorio. La ventana abre vacía, y `icon.png` lo pone el producto | [qt.md](../plataformas/qt.md) |
| `qt/tests/test_theme.py`<br>`test_accessibility.py` | `desktop/tests/` | Canónico | [qt.md](../plataformas/qt.md) |
| `qt/tests/conftest.py` | `desktop/tests/` | Punto de partida: el fixture `screen` con la ventana y las bandas de la app | [qt.md](../plataformas/qt.md) |
| `flet/pyproject.toml`<br>`installer.iss`<br>`build-appimage.sh` | La pieza Flet | Punto de partida | [python.md](../plataformas/python.md), [flet.md](../plataformas/flet.md) |
| `flet/src/api/ruff.toml` | `src/` de la pieza | Canónico | [flet.md](../plataformas/flet.md) |
| `flet/theme.py` | `src/` de la pieza | Punto de partida | [flet.md](../plataformas/flet.md) |
| `flet/src/main.py`<br>`views/home.py`<br>`views/not_found.py`<br>`locales/es/LC_MESSAGES/PIEZA.po`<br>cada `__init__.py` de `api/`, `services/` y `views/` | `src/` de la pieza | Punto de partida: `PRODUCTO` toma el nombre del repositorio, y `PIEZA`, el de la carpeta. La app abre una vista vacía, y `assets/icon.png` lo pone el producto | [flet.md](../plataformas/flet.md) |
| `flet/tests/test_theme.py` | `tests/` de la pieza | Canónico | [flet.md](../plataformas/flet.md) |
| `flet/tests/test_main.py` | `tests/` de la pieza | Punto de partida: la prueba de integración que abre la primera vista | [flet.md](../plataformas/flet.md) |
| `packages/sms/` | `packages/sms/`, si una app de Flet lee el código por SMS | Canónico | [flet.md](../plataformas/flet.md#código-por-sms) |
| `packages/passkey/` | `packages/passkey/`, si una app de Flutter o de Flet usa la passkey en el teléfono, en Windows o en macOS | Canónico | [autenticacion.md](../plataformas/autenticacion.md#passkeys), [flutter.md](../plataformas/flutter.md#passkeys), [flet.md](../plataformas/flet.md#passkeys) |
| `sveltekit/.prettierrc`<br>`knip.json`<br>`pnpm-workspace.yaml`<br>`static/theme.js`<br>`src/lib/version.ts` | Cada superficie SvelteKit | Canónico | [sveltekit.md](../plataformas/sveltekit.md) |
| `sveltekit/.gitignore` | Cada superficie SvelteKit | Punto de partida | [repositorio.md](../repositorio.md), [sveltekit.md](../plataformas/sveltekit.md) |
| `sveltekit/.prettierignore`<br>`eslint.config.js`<br>`vite.config.ts`<br>`playwright.config.ts`<br>`uno.config.ts`<br>`src/lib/theme.ts`<br>`package.json`<br>`tsconfig.json`<br>`project.inlang/settings.json`<br>`messages/es.json`<br>`src/app.html`<br>`src/app.d.ts`<br>`src/hooks.ts`<br>`src/hooks.server.ts`<br>`src/lib/theme.test.ts`<br>`src/routes/+layout.ts`<br>`src/routes/+layout.svelte`<br>`src/routes/+page.svelte`<br>`tests/pages.spec.ts` | Cada superficie SvelteKit | Punto de partida | [sveltekit.md](../plataformas/sveltekit.md) |
| `verification/web/src/lib/verification/camera.svelte.ts`<br>`photo.ts`<br>`photo.test.ts` | `src/lib/verification/` de la web donde una persona verifica su identidad | Canónico | [sveltekit.md](../plataformas/sveltekit.md#verificación) |
| `verification/panel/src/lib/verification/decision.svelte.ts`<br>`decision.test.ts` | `src/lib/verification/` del panel donde se decide | Canónico | [sveltekit.md](../plataformas/sveltekit.md#verificación) |
| `verification/flutter/lib/data/repositories/verification_repository.dart`<br>`data/services/camera_service.dart`<br>`data/services/photo_editor.dart`<br>`domain/models/shot.dart`<br>`domain/models/verifications.dart`<br>`ui/verification/viewfinder_controller.dart`<br>`ui/verification/view_models/` | `lib/` de la app de Flutter, o del paquete de `packages/`, donde una persona verifica su identidad | Canónico | [flutter.md](../plataformas/flutter.md#verificación) |
| `verification/flutter/` (el resto) | La app de Flutter que verifica personas, encima de `flutter/` | Punto de partida: `PIEZA` toma el nombre del paquete, y `DOMINIO`, el del producto | [flutter.md](../plataformas/flutter.md#verificación) |
| `verification/web/`, `panel/` y `both/` (el resto) | La web y el panel que verifican personas, encima de `sveltekit/`: `both/` en las dos piezas | Punto de partida: `DOMINIO` toma el del producto | [sveltekit.md](../plataformas/sveltekit.md#verificación) |
| `flutter/analysis_options.yaml` | Cada app Flutter | Canónico | [flutter.md](../plataformas/flutter.md) |
| `flutter/web/sw.js`<br>`web/flutter_bootstrap.js` | `web/` de cada app Flutter publicada en la web | Canónico | [flutter.md](../plataformas/flutter.md#web) |
| `flutter/.gitignore` | Cada app Flutter | Punto de partida | [repositorio.md](../repositorio.md), [flutter.md](../plataformas/flutter.md) |
| `flutter/pubspec.yaml`<br>`l10n.yaml`<br>`swagger_parser.yaml`<br>`android/settings.gradle.kts`<br>`android/gradle.properties`<br>`android/app/src/main/AndroidManifest.xml`<br>`android/app/src/main/res/xml/locales_config.xml`<br>`ios/ExportOptions.plist`<br>`lib/main.dart`<br>`lib/config/api_base_url.dart`<br>`lib/data/repositories/theme_repository.dart`<br>`lib/routing/router.dart`<br>`lib/l10n/app_es.arb`<br>`lib/ui/core/themes/theme_settings_view_model.dart`<br>`lib/ui/home/widgets/home_screen.dart`<br>`lib/ui/not_found/widgets/not_found_screen.dart`<br>`test/` | Cada app Flutter, encima de lo que deja `flutter create` | Punto de partida: `PIEZA` toma el nombre del paquete, `PRODUCTO` el del repositorio y `DOMINIO-INVERSO.PIEZA` el bundle id de iOS; `EQUIPO` y `PERFIL` los llena el producto. La app abre una pantalla vacía con el tema elegido, y no arranca sin `API_BASE_URL` | [flutter.md](../plataformas/flutter.md) |
| `android/.editorconfig` | `mobile/` | Canónico | [android.md](../plataformas/android.md) |
| `android/gradle/wrapper/gradle-wrapper.properties` | `mobile/gradle/wrapper/` y `android/gradle/wrapper/` de cada app Flutter | Canónico | [android.md](../plataformas/android.md), [flutter.md](../plataformas/flutter.md) |
| `android/.gitignore` | `mobile/` | Punto de partida | [repositorio.md](../repositorio.md), [android.md](../plataformas/android.md) |
