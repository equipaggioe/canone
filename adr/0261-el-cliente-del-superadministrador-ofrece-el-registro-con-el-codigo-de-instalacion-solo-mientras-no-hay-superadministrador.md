# ADR-0261 · El cliente del superadministrador ofrece el registro con el código de instalación solo mientras no hay superadministrador

- **Estado:** Aceptada el 2026-12-01 por el desarrollador, desde banditore: la pantalla de entrada
  del cliente del superadministrador ofrece el registro con el código de instalación si no hay
  superadministrador, y entrar si ya lo hay. Los puntos marcados *(propuesta)* se eligieron al
  construirlo, sin preguntar.
- **Fecha:** 2026-12-01
- **Alcance:** [`plataformas/autenticacion.md`](../plataformas/autenticacion.md),
  «Superadministrador»; `routers/auth.py`, `schemas/auth.py`, `services/registration.py` y
  `tests/test_registration.py` de `plantilla/server/`

## Contexto

`autenticacion.md` fijaba lo que hace el servidor con el código de instalación, pero no dónde lo
pide un cliente. Banditore tenía el servidor listo y ningún cliente que mandara `setupCode`: con
la passkey, el registro tiene que crearla un navegador o un dispositivo, y no se hace a mano.
El panel de equipaggio ofrecía «Tengo el código de instalación» siempre, junto a entrar, también
con el superadministrador ya registrado, cuando el código ya no sirve. El cliente no tenía cómo
saber si el registro seguía abierto.

## Decisión

1. La pantalla de entrada del cliente del superadministrador ofrece el registro con el código de
   instalación mientras no hay superadministrador, y entrar cuando ya lo hay: una de las dos.
2. *(propuesta)* El servidor lo dice en `GET /api/auth/setup`, sin sesión, con `pending` en
   `true` mientras la base no tiene un superadministrador, y con `Cache-Control: no-store`.
3. El registro pide el correo o el teléfono, el código de instalación y el primer autenticador,
   y los manda en una sola petición, como pide «Cuentas».
4. *(propuesta)* Un 403 al registrar dice que el código no sirve o que ya hay un
   superadministrador: el servidor responde lo mismo en los dos casos.

## Consecuencias

- Quien instala encuentra el registro donde entra, y nadie lo ve después.
- Cualquiera puede saber si un producto ya tiene superadministrador. Es lo mismo que dice un
  registro con el código de instalación que responde 403, y no nombra a nadie.

## Descartado

- **Ofrecerlo siempre, junto a entrar:** muestra una opción que ya no sirve.
- **Una ruta propia, como `/setup`:** hay que conocerla para llegar.
