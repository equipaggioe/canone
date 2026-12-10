# ADR-0291 · El código de instalación se comprueba antes de crear la passkey

- **Estado:** Aceptada el 2026-12-10 por el desarrollador
- **Fecha:** 2026-12-10
- **Alcance:** «Superadministrador» de `autenticacion.md`, y la plantilla de `server/`

## Contexto

El registro del primer superadministrador pedía las opciones de la passkey sin el código de
instalación, y el código se comprobaba después, en `register/cookie` o `/token`. Con un código
equivocado, el navegador ya había creado la passkey: quedaba en el dispositivo, sin cuenta, junto
a la del intento que sí entró. Se reprodujo el 2026-12-10 en banditore, con el panel compilado
contra el servidor y el autenticador virtual de Chromium: el dispositivo terminó con dos passkeys
para la misma dirección, y una no servía.

## Decisión

1. `POST /api/auth/register/options` recibe el código de instalación, si lo trae, y responde 403 a
   uno equivocado o a uno que llega con el superadministrador ya registrado, antes de dar las
   opciones.
2. El registro lo sigue comprobando, con el candado de PostgreSQL: dos registros a la vez pueden
   haber recibido las dos opciones.

## Consecuencias

- El cliente del superadministrador manda el código al pedir las opciones y al registrar.
- Probar códigos de instalación ya no pide una ceremonia de passkey por intento. Antes tampoco la
  frenaba: un autenticador de software la hace en milisegundos.

## Descartado

- Una ruta aparte que solo compruebe el código. Es una petición más y una ruta más en el contrato,
  para lo mismo que hacen las opciones.
- Aceptar la passkey huérfana. No da acceso, pero el titular la ve en su gestor junto a la buena,
  y al entrar puede elegir la que no sirve.
