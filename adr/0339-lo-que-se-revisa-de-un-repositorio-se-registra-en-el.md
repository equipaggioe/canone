# ADR-0339 · Lo que se revisa de un repositorio se registra en él

- **Estado:** Aceptada. El 2026-12-26 el desarrollador aceptó que un script guarde lo que se revisa, que lo registre igual una persona o una IA, y que quede en cada repositorio, en git. Se eligió al construirlo *(propuesta)*: el formato, la ruta y que una revisión venza con cualquier cambio de un archivo que se miró.
- **Fecha:** 2026-12-27
- **Alcance:** `README.md`, `repositorio.md`, `scripts/revisar.py`, `scripts/revisiones.py` y `scripts/verificar.py`

## Contexto

De las convenciones, una parte la comprueba una herramienta. El resto se puede revisar leyendo el código, pero lo que alguien encontraba quedaba en una conversación: otra volvía a empezar, y nadie veía qué se había mirado.

## Decisión

1. Lo revisado va en `.canone/revisiones.json` del repositorio, en git: es de ese repositorio, como el ADR con que se aparta de una convención.
2. Una persona y una IA lo registran con el mismo script y el mismo formato, que dice quién fue y cuándo.
3. El script no revisa: rechaza una lista entera si una cita no nombra una sola convención, si un archivo no es de los que git sigue o si no contiene el fragmento citado.
4. Una revisión vence si cambia la convención o un archivo que se miró. Pasa a `por_revisar`, con lo que decía antes.
5. `verificar.py --json` suma las revisiones con estados propios, y un incumplimiento comprobado se muestra antes que ellas. No hacen fallar el CI.
6. Las convenciones de `despliegue.md` que canone prueba en su `infra.yml` no se listan como pendientes de un repositorio: las cumplen los programas de canone.

## Consecuencias

- Cada revisión es un cambio en el repositorio, que se commitea como cualquier otro.
- Un fragmento que existe no prueba que la convención se siga en todo el código: una revisión puede estar mal.
- Un cambio cualquiera de un archivo vence lo que se revisó con él, también si no tiene que ver.
- «Falta» sin archivos, que solo puede decir una persona, no vence hasta que alguien la vuelve a revisar.

## Descartado

- **En una carpeta de Canone:** Canone no guarda datos de las aplicaciones.
- **En una carpeta que git ignora:** se pierde con la máquina, y otra persona no lo ve.
- **Un registro en Markdown para leer:** nadie lo leería entero, y un programa no podría validarlo.
