# ADR-0348 · `database.py` restaura un respaldo junto a lo que está en uso

- **Estado:** Aceptada. El desarrollador pidió el 2026-12-29 restaurar desde Consola, que necesita este programa. Se
  eligieron al construirlo *(propuesta)*: todos los puntos
- **Fecha:** 2026-12-29
- **Alcance:** «Respaldos», «PostgreSQL» y «Estadísticas» de `despliegue.md`, `database.py`, `scripts/infra/backup.sh` y
  `scripts/infra/deploy.sh`

## Contexto

`despliegue.md` decía cómo restaurar, y ningún programa lo hacía. A mano son una decena de pasos, el día en que se
perdieron los datos. Restaurar sobre la base en uso obliga además a borrarla antes de saber si el respaldo sirve.

## Decisión

1. `database.py restore <tar>` restaura la base, los archivos y las estadísticas. No pide la marca de desarrollo:
   restaurar es sobre todo de producción.
2. La receptora saca el respaldo con `restic dump` y lo manda con `scp`.
3. Se restaura en otra base mientras el servidor corre, y al final se cambian los nombres.
4. Después corren las migraciones de la versión activa. Si no arranca, vuelve lo que había.
5. La llave del import de las estadísticas queda como estaba: la unidad ya la tiene.

## Consecuencias

- Un respaldo dañado, o de otra app, no detiene el servidor.
- La máquina necesita lugar para dos copias de la base y de los archivos mientras restaura.
- El respaldo pasa sin cifrar por el disco de las dos máquinas, en una carpeta que solo lee su cuenta.
- Lo que entró después del respaldo se pierde: el programa no guarda lo que reemplaza.

## Descartado

- **`restic restore` en el servidor, por un túnel:** `sshd.conf` no deja abrir ese túnel a la cuenta que administra, y una
  máquina nueva necesitaría la contraseña del respaldo.
- **Borrar la base y restaurar encima:** un respaldo que falla deja la máquina sin nada.
