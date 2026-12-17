# ADR-0303 · Una PC con Windows también limita sus jobs a la vez

- **Estado:** Aceptada. El usuario lo pidió (2026-12-17)
- **Fecha:** 2026-12-17
- **Alcance:** [`runner.md`](../plataformas/runner.md) y `plantilla/runner/runner.ps1`

## Contexto

Una máquina Linux corre a la vez, sumando sus runners, los jobs que dice `--jobs`. Una PC con Windows no tenía límite: cada repositorio tiene su runner, y con varios, sus builds corrían juntos y saturaban la PC. No había un motivo escrito para la diferencia.

En Windows el hook del job no puede dejar el lugar tomado como en Linux, pasándole el archivo abierto a un hijo. Se comprobó el 2026-12-17, con una cuenta común y dos procesos en lugar de dos jobs, que un guardián creado por WMI toma el lugar, que el segundo espera y que lo toma cuando termina el proceso del primero.

## Decisión

1. **`runner.ps1 install` y `prepare` reciben `-Jobs <n>`, 1 si no se da**, como `--jobs` en Linux.
2. **El hook `job-started.ps1` crea con WMI un guardián, `slot.ps1`**, que abre uno de los archivos de `_slots\` solo para él y lo tiene abierto hasta que termina el `Runner.Worker.exe` del job. WMI lo crea fuera de los procesos del job y sin `RUNNER_TRACKING_ID`, para que el runner no lo termine con el job.
3. **`status` dice `jobs`, `busy` y `waiting`**, como en Linux.

## Consecuencias

- Sin comprobar con jobs reales: que la cuenta del servicio, NETWORK SERVICE, pueda crear el guardián con WMI, y que el runner no lo termine antes de que acabe el job. Si lo terminara, el lugar se liberaría antes y el límite no se cumpliría.
- `install` y `prepare` reinician el runner que corre si su `.env` cambia: un job que corre en ese momento se corta.

## Descartado

- **Un semáforo con nombre de Windows:** no se libera si el proceso que lo tiene muere, y un job muerto dejaría el lugar tomado.
