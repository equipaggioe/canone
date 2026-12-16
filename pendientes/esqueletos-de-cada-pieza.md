# Esqueletos del servidor, de Android y de la landing

Tema pendiente: que la plantilla traiga el esqueleto de cada pieza que todavía no lo tiene. «Crear esqueleto» de Consola crea con él una pieza que abre, pasa sus pruebas y cumple [scripts/verificar.py](../scripts/verificar.py), sin código propio de un producto: lo que solo usa una parte de los productos, como la sesión, el push o el mapa, entra después.

## Estado (verificado 2026-12-16)

| Pieza | En la plantilla | Qué falta |
| :--- | :--- | :--- |
| Qt | El esqueleto de [plantilla/qt/](../plantilla/qt/) | — |
| Flet | El esqueleto de [plantilla/flet/](../plantilla/flet/), con su prueba de integración | — |
| Flutter | El esqueleto de [plantilla/flutter/](../plantilla/flutter/), encima de lo que deja `flutter create` | `backup_rules.xml` y `data_extraction_rules.xml` entran con la sesión, y `App.kt` con el push: no son de toda app |
| SvelteKit | El esqueleto de una web o un panel en [plantilla/sveltekit/](../plantilla/sveltekit/), que pasa el job `web` de CI y `verificar.py --repo` | La landing: el aviso de privacidad, la baja de la cuenta y el `fallback` `404.html` de una pieza toda prerenderizada |
| Servidor | [plantilla/server/](../plantilla/server/) es un servidor con cuentas: 89 de sus 129 archivos tocan cuentas o sesiones, y `main.py` incluye siempre sus rutas | Un servidor base, sin cuentas, que [fastapi.md](../plataformas/fastapi.md#proyecto) ya distingue del que tiene `models/account/` |
| Android | `.editorconfig`, el wrapper de Gradle y `.gitignore` | Todo el árbol de [android.md](../plataformas/android.md#proyecto) |

## Plan

### 1. La landing

- `plantilla/sveltekit/` suma lo de la landing de [sveltekit.md](../plataformas/sveltekit.md#proyecto): `src/lib/content/legal/es/Privacy.svelte`, `src/routes/privacy/+page.svelte` y `src/routes/delete-account/+page.svelte`, que llama a `DELETE /api/account`, y el `fallback` `404.html`.
- Consola vuelve a ofrecer `landing` en «Crear esqueleto» para SvelteKit.

### 2. Servidor base

- `plantilla/server/` queda como el servidor base: los archivos canónicos que nombra [fastapi.md](../plataformas/fastapi.md#proyecto), `main.py`, `config.py`, `errors.py`, las rutas `health` y `problems`, las pruebas canónicas y una migración inicial sin cuentas.
- *(propuesta)* Las cuentas pasan a `plantilla/server-cuentas/`: los archivos que nombra la plantilla de cada sección de [autenticacion.md](../plataformas/autenticacion.md), y las versiones con cuentas de los puntos de partida que cambian, como `main.py`, `config.py`, `tests/conftest.py` y la migración. Una pieza con cuentas copia las dos carpetas, la segunda encima.
- La CI de Canone prueba las dos: la base sola y la base con las cuentas.
- Consola suma el tipo «Servidor de FastAPI», en `server/`, con la casilla «Con cuentas».

### 3. Android

- `plantilla/android/` suma, como punto de partida, el árbol de [android.md](../plataformas/android.md#proyecto) que sirve a toda app:
  - `settings.gradle.kts`, `build.gradle.kts`, `gradle.properties` y `gradle/libs.versions.toml`, con las versiones de [stack.md](../stack.md#android), ktlint, `com.autonomousapps.dependency-analysis` y lint con `warningsAsErrors`;
  - `app/build.gradle.kts`, con el dispositivo administrado `pixel6`;
  - `App.kt`, con `@HiltAndroidApp`, y `MainActivity.kt`, con Compose;
  - `ui/theme/`, con el tema y el modo elegidos guardados en Preferences DataStore, sobre el `ColorTheme.kt` de `scripts/tokens.py`;
  - `res/values/strings.xml`, `res/resources.properties` y la primera pantalla;
  - una prueba unitaria de su ViewModel y una de UI con `enableAccessibilityChecks()`.
- Red, Retrofit y los datos locales entran cuando un producto los usa: `buildHealth` falla con una dependencia que no se usa.
- Consola suma el tipo «App de Android», en `mobile/`.
- Se comprueba con `./gradlew ktlintCheck lint testDebugUnitTest buildHealth` en la distro de pruebas. Las pruebas de UI corren en el emulador del dispositivo administrado, que necesita KVM: las corre la CI del primer repositorio.

## Cuándo se retoma

En ese orden: la landing, que completa SvelteKit; después el servidor base y Android.
