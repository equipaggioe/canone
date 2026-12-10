# ADR-0286 · Las passkeys del superadministrador no se sincronizan

- **Estado:** Reemplazada por [ADR-0289](0289-el-titular-elige-donde-guarda-su-passkey-y-ve-si-se-sincroniza.md)
- **Fecha:** 2026-12-09
- **Alcance:** «Superadministrador» de `autenticacion.md`, y la plantilla de `server/`

## Contexto

La mayoría de las passkeys de hoy se sincronizan: Google, Apple o un gestor de contraseñas copian
la misma clave a todos los dispositivos de la cuenta. NIST SP 800-63B-4 las acepta hasta AAL2,
pero no en AAL3, porque la clave se puede exportar (§2.3.1). Su Apéndice B pide suponer que
cualquier passkey sincronizada puede estar compartida, y permite usar el flag BE para restringirlas.
El superadministrador administra todo el producto: con una passkey sincronizada, su acceso vale lo
que la cuenta de Google o de Apple, y puede compartirse sin que el servidor lo sepa.

## Decisión

1. El superadministrador usa solo passkeys que quedan en su dispositivo, como una llave de
   seguridad. Una con el flag BE responde 403 de tipo `device-bound-passkey-required` al
   registrarse con el código de instalación, al vincularla, al recuperar la cuenta, al entrar y al
   volver a autenticarse.
2. El superadministrador tiene dos, una guardada como respaldo.
3. Una cuenta que pasa a superadministrador sin una passkey así vincula una con el código de
   recuperación, en la dirección que le pone otro superadministrador.
4. *(propuesta)* `authenticators.check_bound` responde el 403 al registrar, vincular y recuperar.
   Al entrar, `passkeys.check` mira el `backup_eligible` guardado y deja el evento sin contar un
   fallo, como con el flag UV.
5. *(propuesta)* El tipo de problema se llama `device-bound-passkey-required`.

## Consecuencias

- En la práctica, el superadministrador compra dos llaves FIDO2. iPhone, Mac y Android con Google
  crean siempre passkeys que pueden sincronizarse.
- El flag lo declara el autenticador, sin atestación: impide sincronizar por descuido, no detiene a
  quien modifica su navegador para mentir.
- Las cuentas que no son de superadministrador no cambian.

## Descartado

- Aceptar las passkeys sincronizadas, que NIST permite en AAL2: el acceso al panel dependería de la
  cuenta de Google o de Apple.
- Solo avisar: no protege.
