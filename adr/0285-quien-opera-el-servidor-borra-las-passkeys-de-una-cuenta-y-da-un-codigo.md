# ADR-0285 · Quien opera el servidor borra las passkeys de una cuenta y da un código

- **Estado:** Aceptada el 2026-12-09 por el desarrollador. El punto 5 es *(propuesta)*
- **Fecha:** 2026-12-09
- **Alcance:** «Recuperación» de `autenticacion.md`, «Tareas» de `fastapi.md`, «Procesos» de
  `despliegue.md`, y la plantilla de `server/`
- **Reemplaza a:** [ADR-0283](0283-quien-opera-el-servidor-recupera-al-unico-superadministrador-con-una-tarea.md)

## Contexto

Si roban el dispositivo con la única passkey de un superadministrador, y no le queda una sesión
abierta en otro equipo, no puede entrar al panel ni para borrarla. El ADR-0283 proponía una tarea
que abría la recuperación y mandaba el código por SMS o por correo, pero ese código puede llegar
al mismo teléfono robado, y la passkey robada seguía vinculada mientras tanto.

## Decisión

1. `python -m app.tasks reset-passkeys <correo o teléfono>` borra en el momento las passkeys de la
   cuenta y cierra sus sesiones, cancela su recuperación pendiente, avisa a todas sus direcciones
   y deja el evento.
2. La tarea escribe en la terminal un código de recuperación para esa dirección, que vale aunque
   la cuenta sea de un superadministrador, hasta que entra. No viaja por SMS ni por correo. Quien
   tiene la máquina ya controla la base, así que mostrarlo ahí no le da a nadie más poder.
3. Con el código, el titular vincula una passkey nueva por la recuperación de siempre, que se
   aplica en el momento porque la cuenta ya no tiene passkeys.
4. Vale para cualquier cuenta, haya o no otro superadministrador: es el último recurso.
5. *(propuesta)* Una tarea con argumento va en `COMMANDS` de `tasks.py`, y escribe en la salida
   estándar, no en el log. `despliegue.md` la corre con `systemd-run --pipe`, con la cuenta y las
   credenciales del servidor. El aviso es `Notice.PASSKEYS_RESET`.

## Consecuencias

- Borrar la última passkey desde el panel solo le sirve a quien todavía la tiene en otro
  dispositivo, como una passkey sincronizada, porque borrarla pide volver a autenticarse con una
  passkey. Sin ella, la única forma de revocarla es esta tarea.
- El código vence a los 10 minutos y se invalida al tercer intento, como cualquier código de
  recuperación.

## Descartado

- La tarea del ADR-0283: manda el código al teléfono o al correo, que pueden estar comprometidos,
  y no revoca la passkey robada.
- Borrar las passkeys con SQL a mano: sin aviso, sin evento, sin prueba, y sin un camino para
  vincular la nueva.
