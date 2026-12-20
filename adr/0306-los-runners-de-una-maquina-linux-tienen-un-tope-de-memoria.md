# ADR-0306 · Los runners de una máquina Linux tienen un tope de memoria

- **Estado:** Aceptada. El usuario lo pidió (2026-12-18): un tope de memoria al servicio del runner. El punto 3 lo reemplaza el [ADR-0307](0307-el-tope-de-memoria-de-los-runners-lo-elige-cada-maquina.md)
- **Fecha:** 2026-12-18
- **Alcance:** [`runner.md`](../plataformas/runner.md), `plantilla/runner/runner.py` y `scripts/infra/runner.sh`

## Contexto

El 2026-12-18, el VPS de los runners, de 2 vCPU y 4 GB de RAM con 4 GB de swap, dejó de contestar dos veces durante `flutter build apk` de un job de release. El journal terminaba en `systemd-journald: Under memory pressure, flushing caches`, `ssh` respondía `Connection timed out during banner exchange`, y GitHub cortó los dos jobs con «The self-hosted runner lost communication with the server». Solo volvió reiniciando la máquina desde el panel del proveedor. La swap no lo evitó: lo que se quedó sin memoria fue la máquina entera, también `sshd` y el runner que avisaba a GitHub.

En un cgroup con `MemoryMax`, el kernel mata dentro del cgroup el proceso que lo pasa (`CONSTRAINT_MEMCG`) y el resto del sistema sigue ([comprobaciones/runner.md](../comprobaciones/runner.md)).

## Decisión

1. Los runners de una máquina Linux y sus jobs corren en `runner.slice`, que `prepare` escribe con `MemoryMax`.
2. Cada servicio de un runner entra al slice por un `.conf` en su carpeta `.d`, sin tocar la unidad que escribe `svc.sh`. `install` lo deja antes de arrancar el runner, `prepare` se lo da a los runners que ya están y los reinicia si cambió, y `remove` y `remove --uninstall` lo borran con el slice.
3. *(propuesta)* El tope es el 90 % de la memoria de la máquina: deja a `sshd`, `systemd` y `journald` lo que necesitan en una máquina de 4 GB y crece solo si se le agrega memoria.
4. *(propuesta)* La swap queda para los jobs (`MemorySwapMax` no se toca): un pico de Gradle puede seguir yéndose a la swap en vez de matar el job.

## Consecuencias

- Un job que pide más memoria que el tope falla, con un `Killed` del kernel en su log, en vez de colgar la máquina.
- Correr `prepare` en una máquina que ya tenía runners los reinicia una vez para meterlos en el slice, y corta el job que corra en ese momento.

## Descartado

- **`MemoryMax` en cada servicio:** con `--jobs 2` cada runner podría tomar el tope entero y entre los dos pasar la memoria de la máquina.
- **`MemoryHigh`:** frena el cgroup antes de llegar al tope, y un job que ya cabe tardaría más sin que nada lo pida.
