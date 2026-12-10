# ADR-0289 · El titular elige dónde guarda su passkey, y ve si se sincroniza

- **Estado:** Aceptada el 2026-12-09 por el desarrollador. El punto 3 es *(propuesta)*
- **Fecha:** 2026-12-09
- **Alcance:** «Passkeys» y «Superadministrador» de `autenticacion.md`, y la plantilla de `server/`
- **Reemplaza a:** [ADR-0286](0286-las-passkeys-del-superadministrador-no-se-sincronizan.md)

## Contexto

El ADR-0286 dejaba al superadministrador solo con passkeys que no se sincronizan. En la práctica
obligaba a comprar una llave de seguridad o a entrar solo desde una PC con Windows Hello, y dejaba
fuera al teléfono, que con Google o Apple siempre sincroniza. NIST SP 800-63B-4 acepta las passkeys
sincronizadas en AAL2, y quien quiere una que no se copie puede elegir una llave o Windows Hello.

## Decisión

1. El servidor acepta cualquier passkey, también del superadministrador: el titular elige si la
   guarda en Google, en Apple, en un gestor de contraseñas, en Windows Hello o en una llave.
2. Cada passkey dice si puede sincronizarse a otros dispositivos, para que el titular lo vea.
3. *(propuesta)* `PasskeyView` lleva `backup_eligible`, el flag BE que el servidor ya guardaba.

## Consecuencias

- La seguridad de una passkey sincronizada es la de la cuenta de Google, de Apple o del gestor
  que la guarda.

## Descartado

- Exigir passkeys que no se sincronizan, del ADR-0286: el costo no vale lo que protege en un
  producto como los de canone.
