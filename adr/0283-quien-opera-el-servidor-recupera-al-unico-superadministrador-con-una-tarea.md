# ADR-0283 · Quien opera el servidor recupera al único superadministrador con una tarea

- **Estado:** Reemplazada por [ADR-0285](0285-quien-opera-el-servidor-borra-las-passkeys-de-una-cuenta-y-da-un-codigo.md)
- **Fecha:** 2026-12-09
- **Alcance:** «Recuperación» de `autenticacion.md`, `despliegue.md` y la plantilla de `server/`

## Contexto

`autenticacion.md` dice que al superadministrador lo recupera otro superadministrador, y al único,
quien opera el servidor, pero no dice cómo. El titular puede borrar su última passkey para revocar
la de un dispositivo perdido. Si un producto entra al panel solo con passkey y tiene un solo
superadministrador, la cuenta queda sin entrar.

Hoy la única salida sería escribir en la base a mano. Eso se salta los avisos y el registro de
eventos, y no tiene prueba.

## Decisión

1. `python -m app.tasks recover-superadmin <correo o teléfono>` abre la recuperación del único
   superadministrador en esa dirección, como cuando otro superadministrador la abre: con
   `recovery.reopen` y `granted=True`.
2. La tarea corre con las credenciales del servidor, como las demás de `app.tasks`, y solo con un
   superadministrador en la base. Con más de uno responde con un error: lo recupera otro.
3. Deja su evento en el registro de eventos, sin actor y con la dirección, y avisa a todas las
   direcciones de aviso de la cuenta.
4. `despliegue.md` dice cómo se corre en el servidor.

## Consecuencias

- La frase «al único, quien opera el servidor» de `autenticacion.md` pasa a tener un procedimiento.
- Mientras no se confirme, la recomendación de NIST SP 800-63B-4 §4.1.2.1 sigue siendo la
  salida: mantener al menos dos maneras de entrar, como dos passkeys o dos superadministradores.

## Descartado

- Un procedimiento escrito con SQL a mano: es frágil, se salta los avisos y los eventos, y no tiene
  prueba.
