# ADR-0347 · La receptora entra con una llave propia, que agrega `install.py`

- **Estado:** Aceptada. El desarrollador aprobó el 2026-12-29 construir los respaldos con este diseño. Se eligieron al
  construirlo *(propuesta)*: los puntos 3 a 5
- **Fecha:** 2026-12-29
- **Alcance:** «Respaldos» y «SSH» de `despliegue.md`, `install.py`, `plantilla/receiver/` y `scripts/infra/backup.sh`

## Contexto

`backup.sh` y `backup.ps1` llamaban a `ssh` sin llave ni puerto. Usaban la llave por defecto de la receptora y el 22,
así que no servían con una llave solo para respaldos ni detrás del NAT de un proveedor (`nat.md`). La llave de la
receptora se agregaba a mano en `/etc/<app>/receivers`. Ninguna máquina tenía un respaldo.

## Decisión

1. `install.py --receiver <llave>` agrega la llave pública de una receptora a `/etc/<app>/receivers`, y solo agrega,
   como `--key` y `--signer`.
2. `backup.sh` y `backup.ps1` reciben la llave y el puerto de `ssh`. Los dos son opcionales.
3. Con una llave, `ssh` prueba solo esa: `sshd` cuenta cada una del agente como un intento.
4. `ssh` no pregunta nada: el programa puede correr sin nadie delante, y una pregunta lo dejaría esperando.
5. Los dos fallan si otro programa escucha en el 8001: el respaldo le llegaría a él.

## Consecuencias

- Una llave robada solo pide un respaldo: no es la de ninguna cuenta.
- Una llave con frase de paso necesita un agente, y la receptora tiene que conocer ya la huella del servidor.
- Retirar una receptora es borrar su línea a mano.

## Descartado

- **Usar la llave de quien administra:** `sshd` la aceptaría, pero quien la tiene entra a la máquina.
- **Un programa aparte para agregar la llave:** `install.py` ya agrega las otras dos.
