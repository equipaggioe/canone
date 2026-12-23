# Qué tecnología usa una app según quién la usa

Tema pendiente: **sin decidir**.

## Estado (verificado 2026-12-01)

[flutter.md](../plataformas/flutter.md) dice que la app sale en Android y en iOS, y [despliegue.md](../plataformas/despliegue.md#versiones) que la PWA de SvelteKit es `web/`. «Caddy» de [despliegue.md](../plataformas/despliegue.md#caddy) pone `landing` en `/`, `web` en `/web/` y `panel` en `/panel/` del dominio, y una app de `mobile/` publicada en la web, en su propia ruta, `/<nombre>/`. `install.py` todavía no sirve esa ruta: `release.yml` no compila la PWA ni la lleva en el artefacto, y no hay `--pwa`. Nada decide la tecnología por el público de la app.

posta tiene dos apps en Flutter, cada una pensada para Android y como PWA: MobileCustomer, la del cliente que manda paquetes, y MobileOperations, la del empleado de sucursal. Sus PWA no se publican.

banditore tiene dos apps en Flutter, `mobile-customer/` y `mobile-vendor/`, y las ofrece como PWA mientras no tenga la cuenta de iOS, en `/cliente/` y `/vendedor/`: su `web/` es un panel de vendedores en SvelteKit. Para servirlas propone los puntos 2 a 8 del [ADR-0257](../adr/0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propia-ruta.md), y para la passkey de esa PWA, el [ADR-0258](../adr/0258-una-app-de-flutter-en-la-web-usa-la-passkey-con-navigator-credentials.md), los dos sin confirmar.

## Qué hay que decidir

La dirección que dio el desarrollador el 2026-11-18, sin cerrar todavía:

| Público | Propuesta | Qué falta decidir |
| :--- | :--- | :--- |
| Clientes | Solo PWA, en SvelteKit | Si es `web/` u otra pieza, y en qué ruta |
| Operadores | Android, y por ahora también PWA | Si esa PWA sale de Flutter o de SvelteKit. Si sale de Flutter, va en su propia ruta |

Para los operadores, los puntos 2 a 8 del ADR-0257 dicen cómo se sirve una PWA de Flutter si se confirman.

Cuando `release.yml` compile la PWA, la compila con `--no-web-resources-cdn` y corre después `scripts/pwa.py` («Entrega» de `flutter.md`), e `install.py` pone en su ruta la CSP de «Caddy» de `despliegue.md`. Esa CSP se comprobó con una PWA de Flutter; con una de Flet, que corre Pyodide, se comprueba al servirla.

Con eso cambian `flutter.md`, «Caddy» y «Versiones» de `despliegue.md`, los hosts de Consola (`canone.hosts`) y `install.py --without`.

## Cuándo se retoma

Antes de publicar las apps de posta, y antes de que otro producto agregue una app para sus clientes.
