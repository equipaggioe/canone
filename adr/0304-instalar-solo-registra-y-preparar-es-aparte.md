# ADR-0304 · Instalar solo registra, y preparar es aparte

- **Estado:** Aceptada. El usuario lo pidió (2026-12-17)
- **Fecha:** 2026-12-17
- **Alcance:** [`runner.md`](../plataformas/runner.md), `plantilla/runner/runner.py` y `plantilla/runner/runner.ps1`

## Contexto

`install` preparaba la máquina antes de registrar: subía los paquetes, reescribía el límite de jobs y el entorno de los runners que ya tenía, y reiniciaba el que corría si su `.env` cambiaba. Quien solo quería sumar el runner de un repositorio, como «Jobs propios» de Consola, preparaba de paso la máquina entera sin decirlo, con los datos de la máquina que tuviera a mano.

## Decisión

1. **`install` registra los runners de los repositorios que se le dan y no toca nada más de la máquina.** Si la máquina no está preparada, se detiene y lo dice.
2. **`install --prepare` (`-Prepare` en Windows) prepara la máquina antes de registrar**, en una sola corrida: en Windows, una sola elevación.
3. **`prepare` sigue igual:** prepara sin registrar.

## Consecuencias

- Una máquina preparada con un `runner.ps1` anterior al [ADR-0303](0303-una-pc-con-windows-tambien-limita-sus-jobs-a-la-vez.md) no tiene `job-started.ps1`, y `install` sin `-Prepare` se detiene en ella hasta que se prepare de nuevo.
- Cambiar `--jobs` o poner al día la máquina es solo de `prepare` o de `install --prepare`.
