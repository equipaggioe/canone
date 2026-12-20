# ADR-0307 · El tope de memoria de los runners lo elige cada máquina

- **Estado:** Aceptada. El usuario lo pidió (2026-12-18): elegir desde Consola la memoria máxima de los runners de cada máquina, como 4 GB o un porcentaje, en todos los casos útiles, también en Windows. Reemplaza el punto 3 del [ADR-0306](0306-los-runners-de-una-maquina-linux-tienen-un-tope-de-memoria.md).
- **Fecha:** 2026-12-18
- **Alcance:** [`runner.md`](../plataformas/runner.md), `plantilla/runner/runner.py`, `plantilla/runner/runner.ps1` y `scripts/infra/runner.sh`

## Contexto

El tope de [ADR-0306](0306-los-runners-de-una-maquina-linux-tienen-un-tope-de-memoria.md) era el 90 % de la memoria, fijo. Le sirve a un VPS dedicado a los runners, pero no a una PC que se usa para otras cosas mientras corre jobs, donde quien despliega quiere dejarles, por ejemplo, 4 GB. Windows no tenía tope.

`systemctl daemon-reload` no cambia el `MemoryMax` de un slice que ya corre: la unidad dice el valor nuevo y el cgroup sigue con el anterior. `systemctl set-property --runtime` sí lo cambia en el momento, también en un slice detenido. En Windows, un job object con `JobMemoryLimit` limita también a los procesos que arrancan después los procesos que tiene adentro, y el que pide más recibe un error de falta de memoria ([comprobaciones/runner.md](../comprobaciones/runner.md)).

## Decisión

1. `prepare` e `install --prepare` toman `--memory` (`-Memory` en Windows): un tamaño, como `4G`, o un porcentaje, como `50%`. Sin él, el 90 % de antes. Es de la máquina, como `--jobs`, y lo comparten todos sus jobs.
2. En Linux, `prepare` lo escribe en `runner.slice` y además lo pone con `systemctl set-property --runtime`: vale en el momento, sin reiniciar los runners.
3. En Windows, el hook de cada job mete su `Runner.Worker.exe` en el job object `runner-memory` de la PC, con el tope en `JobMemoryLimit`.
4. *(propuesta)* Un porcentaje en Windows se calcula en bytes al correr `prepare`, con la memoria física de la PC.
5. *(propuesta)* El código del job object va en `memory.cs`, que el hook compila con `Add-Type` en cada job.

## Consecuencias

- Un `--memory` nuevo no corta el job que corre en Linux. En Windows vale desde el siguiente job.
- En Windows el tope cuenta la memoria que se reserva y no solo la que se usa, así que es más estricto que en Linux. El proceso que lo pasa recibe un error de falta de memoria en vez de morir.
- `Add-Type` agrega un par de segundos al inicio de cada job de Windows.
- Sin probar: el job object con la cuenta `NETWORK SERVICE` y con un runner real. Se probó con la cuenta del usuario y un `Runner.Worker.exe` falso.

## Descartado

- **Un tope por job:** un workflow no puede pedirlo, porque los jobs corren con la cuenta `runner`, sin `sudo`, y el mismo job puede caer en cualquier máquina de su sistema o en GitHub.
- **Reiniciar los runners para aplicar el tope nuevo:** cortaría el job que corre, y `set-property` lo cambia sin eso.
