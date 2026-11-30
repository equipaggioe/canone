# Qué tecnología usa una app según quién la usa

Tema pendiente: **sin decidir**.

## Estado (verificado 2026-11-30)

[flutter.md](../plataformas/flutter.md) dice que la app sale en Android y en iOS, y [despliegue.md](../plataformas/despliegue.md#versiones) que la PWA es `web/`, en SvelteKit. Caddy sirve solo `landing` en el dominio, `web` en `app.` y `panel` en `panel.`. Nada decide la tecnología por el público de la app, ni dónde vive una segunda PWA.

posta tiene dos apps en Flutter, cada una pensada para Android y como PWA: MobileCustomer, la del cliente que manda paquetes, y MobileOperations, la del empleado de sucursal. Sus PWA no se publican.

banditore tiene dos apps en Flutter, `mobile-customer/` y `mobile-vendor/`, y las ofrece como PWA mientras no tenga la cuenta de iOS, en `cliente.<dominio>` y `vendedor.<dominio>`: su `app.<dominio>` es de `web/`, un panel de vendedores en SvelteKit. Para eso propone el [ADR-0257](../adr/0257-una-app-de-flutter-publicada-en-la-web-es-una-pwa-en-su-propio-host.md), con la PWA de una app de Flutter en su propio host, y el [ADR-0258](../adr/0258-una-app-de-flutter-en-la-web-usa-la-passkey-con-navigator-credentials.md), con la passkey de esa PWA. Los dos están en «Propuesta».

## Qué hay que decidir

La dirección que dio el desarrollador el 2026-11-18, sin cerrar todavía:

| Público | Propuesta | Qué falta decidir |
| :--- | :--- | :--- |
| Clientes | Solo PWA, en SvelteKit | Si es `web/` u otra pieza, y en qué host |
| Operadores | Android, y por ahora también PWA | En qué host va esa PWA, y si sale de Flutter o de SvelteKit |

Para los operadores, el ADR-0257 responde las dos preguntas si se confirma: la PWA sale de Flutter, en el host que declara el repositorio.

Con eso cambian `flutter.md`, «Caddy» y «Versiones» de `despliegue.md`, los hosts de Consola (`canone.hosts`) y `install.py --without`.

## Cuándo se retoma

Antes de publicar las apps de posta, y antes de que otro producto agregue una app para sus clientes.
