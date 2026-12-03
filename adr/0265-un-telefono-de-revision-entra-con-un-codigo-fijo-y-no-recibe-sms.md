# ADR-0265 · Un teléfono de revisión entra con un código fijo y no recibe SMS

- **Estado:** Aceptada el 2026-12-03 por el desarrollador: un teléfono de revisión, en `Settings`,
  con un código fijo y sin SMS, y para banditore el número ficticio +1 202 555 0142. Los puntos
  marcados *(propuesta)* se eligieron al construirlo, sin preguntar.
- **Fecha:** 2026-12-03
- **Alcance:** «Código por SMS» de [`plataformas/autenticacion.md`](../plataformas/autenticacion.md);
  `config.py`, `services/codes.py` y `tests/test_sms.py` de `plantilla/server/`; `ci.yml` de
  `plantilla/.github/workflows/`; `.github/workflows/infra.yml` y `scripts/infra/deploy.sh`

## Contexto

Quien revisa una app en Google Play no recibe el SMS con el código para entrar, y una app que entra
solo con passkey o con el código por SMS no tiene otra credencial que darle. Google Play pide, para
una app que suele pedir un código de un solo uso, «reusable login credentials that can bypass these
requirements», válidas siempre y desde cualquier lugar
([*Requirements for providing sign in details for review*](https://support.google.com/googleplay/android-developer/answer/15748846)).
La App Store pide una cuenta demo activa (pauta 2.1 de las *App Review Guidelines*).

Firebase Authentication resuelve lo mismo con números de prueba: números que no existen, como los
555 de Norteamérica, cada uno con un código de 6 dígitos difícil de adivinar, guardados con cuidado
porque la sesión vale como la de un usuario real
([*Authenticate with phone number on Android*](https://firebase.google.com/docs/auth/android/phone-auth)).

## Decisión

1. Un teléfono de revisión es un número que no existe con un código fijo: no recibe SMS, y su
   código vale para entrar.
2. Los teléfonos de revisión son `review_codes` de `Settings`, cada número en E.164 con su código de
   6 dígitos, y `{}` en un despliegue sin ninguno.
3. *(propuesta)* El código fijo vale para todo lo que manda un código al teléfono: entrar,
   registrarse y recuperar la cuenta. Se pide igual que cualquier otro, con sus límites, sus tres
   intentos y los fallos que deshabilitan el teléfono.
4. *(propuesta)* El número sale de los 555-0100 a 555-0199 de Norteamérica, reservados para uso
   ficticio, y el código se elige al azar.

## Consecuencias

- Quien conoce el número y el código entra a esa cuenta: lleva solo datos de prueba, y el código
  va solo en el formulario de la tienda y en las credenciales de la máquina.
- Cambiar el código es cambiar `review_codes` con `credentials.py`, sin una versión nueva.
- Alguien que pruebe códigos al azar contra el número deshabilita el teléfono como cualquier otro,
  y el revisor no entra hasta que vuelve a habilitarse.
- Cada despliegue escribe `review_codes`, aunque sea `{}`: como todo campo de `Settings`, sin él el
  servidor no arranca.

## Descartado

- **Un número real que reciba los SMS:** el revisor no los ve, y el código cambia en cada pedido.
- **La contraseña solo para el revisor:** monta las rutas de la contraseña para todas las cuentas
  de un producto que no la usa.
- **Un modo demo en la app:** la App Store lo acepta solo con su aprobación previa, y la app
  tendría un camino que no pasa por el servidor real.
- **Un número propio del desarrollador:** si un día deja de ser suyo, el código fijo abre la cuenta
  a quien lo tenga, y no hace falta ver su actividad: los intentos quedan en `event_log`.
