# Qt y Flet en el primer repositorio que los use

Tema pendiente: lo que solo se comprueba en un repositorio real.

## Estado (verificado 2026-11-13)

Un repositorio temporal corrió en GitHub Actions la CI de Flet y de Qt, el AAB firmado, el AppImage, el `setup.exe` y `pyside6-deploy` en Linux y Windows, con el ejecutable leyendo su versión. Lo que falló se corrigió en la plantilla (commit `d862fad`).

| Pieza | Estado |
| :--- | :--- |
| `gh release upload` del job `desktop` | Corrió en Windows con el tag v0.0.2 de posta (2026-11-18): `pyside6-deploy` tardó 32 min en el runner, y `install.py --desktop windows` dejó `desktop-windows.exe` en `/srv/posta/downloads/`, servido por Caddy |
| `gh release upload` de los jobs `flet-mobile` y `flet-desktop` | **Nunca corrió**: necesita un tag de un repositorio real |
| La subida del AAB de Flet a Play | Pendiente en [01-play-y-apk-universal.md](01-play-y-apk-universal.md) |
| keyring y `QWebSocket` en Qt, y httpx-ws y `SecureStorage` en Flet | Fuera de la plantilla: cada pieza los declara con la sesión y el WebSocket. Ninguna prueba los usó en ejecución |

## Cuándo se retoma

Con el primer repositorio que tenga una pieza en Qt o en Flet: su primer tag prueba la subida al release, y su código, keyring, el WebSocket y el almacenamiento seguro.

