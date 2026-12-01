# Qué tecnología usa una app según quién la usa

Tema pendiente: **sin decidir**.

## Estado (verificado 2026-12-01)

[flutter.md](../plataformas/flutter.md) dice que la app sale en Android y en iOS, y [despliegue.md](../plataformas/despliegue.md#versiones) que la PWA es `web/`, en SvelteKit. Caddy sirve solo `landing` en `/`, `web` en `/web/` y `panel` en `/panel/` del dominio ([ADR-0262](../adr/0262-cada-superficie-tiene-su-ruta-en-el-dominio-y-la-web-y-el-panel-comparten-la-sesion.md)). Nada decide la tecnología por el público de la app, ni dónde vive una segunda PWA.

posta tiene dos apps en Flutter, cada una pensada para Android y como PWA: MobileCustomer, la del cliente que manda paquetes, y MobileOperations, la del empleado de sucursal. Sus PWA no se publican.

banditore tiene dos apps en Flutter, `mobile-customer/` y `mobile-vendor/`, y las ofrece como PWA mientras no tenga la cuenta de iOS, en `/cliente/` y `/vendedor/`: su `web/` es un panel de vendedores en SvelteKit. Para eso propone el [ADR-0257](../adr/0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propia-ruta.md), con la PWA de una app de Flutter en su propia ruta, y el [ADR-0258](../adr/0258-una-app-de-flutter-en-la-web-usa-la-passkey-con-navigator-credentials.md), con la passkey de esa PWA. Los dos están en «Propuesta».

## Qué hay que decidir

La dirección que dio el desarrollador el 2026-11-18, sin cerrar todavía:

| Público | Propuesta | Qué falta decidir |
| :--- | :--- | :--- |
| Clientes | Solo PWA, en SvelteKit | Si es `web/` u otra pieza, y en qué ruta |
| Operadores | Android, y por ahora también PWA | En qué ruta va esa PWA, y si sale de Flutter o de SvelteKit |

Para los operadores, el ADR-0257 responde las dos preguntas si se confirma: la PWA sale de Flutter, en la ruta que fija el repositorio.

Con eso cambian `flutter.md`, «Caddy» y «Versiones» de `despliegue.md`, los hosts de Consola (`canone.hosts`) y `install.py --without`.

## Cuándo se retoma

Antes de publicar las apps de posta, y antes de que otro producto agregue una app para sus clientes.
