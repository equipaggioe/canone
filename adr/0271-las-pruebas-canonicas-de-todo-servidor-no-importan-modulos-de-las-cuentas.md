# ADR-0271 · Las pruebas canónicas de todo servidor no importan módulos de las cuentas

- **Estado:** Aceptada el 2026-12-05 por el desarrollador, que pidió registrarla.
- **Fecha:** 2026-12-05
- **Alcance:** `plantilla/README.md` y `plantilla/server/tests/test_tasks.py`

## Contexto

`test_tasks.py` es canónico en todo servidor (`CANONICOS` de `verificar.py`), con cuentas o sin
ellas. Desde ADR-0251, `test_each_round_has_its_own_trace` cambia el cliente de Web Push por uno
que no hace nada, porque `tasks.run` lo cierra al terminar, y para eso importaba
`from app.services import files, web_push`.

`services/web_push.py` es de un servidor con cuentas (`CUENTAS` de `verificar.py`). En un servidor
sin cuentas no existe: en el de bot, `importlib.util.find_spec("app.services.web_push")` da
`None`, y su `tasks.py` importa solo `events` y `files`. Con ese import, pytest no podía ni cargar
`test_tasks.py` en bot, y las pruebas del barrido y de los workers no corrían.

## Decisión

1. Un archivo canónico de todo servidor no importa un módulo que solo existe con cuentas
   (`plantilla/README.md`).
2. `test_tasks.py` toma el módulo de Web Push del `tasks` del servidor, con
   `getattr(tasks, "web_push", None)`, y cambia su cliente solo si está: un servidor con cuentas lo
   importa en `tasks.py` y lo cierra al terminar; uno sin cuentas no lo tiene.

## Consecuencias

- bot, posta y raccolta, sin cuentas, y banditore y equipaggio, con cuentas, copian la versión
  nueva de `test_tasks.py`. Hasta copiarla, `verificar.py --repo` reporta su copia como separada del
  canónico.
- Una prueba canónica nueva que necesite algo de las cuentas va en las de `CUENTAS`, o lo toma del
  módulo del servidor que lo usa, como esta.

## Descartado

- **Pasar `test_tasks.py` a las pruebas de `CUENTAS`.** El barrido de archivos y los workers son de
  todo servidor, y uno sin cuentas se quedaría sin esas pruebas.
- **Un `pytest.importorskip("app.services.web_push")`.** Saltaría el archivo entero en un servidor
  sin cuentas, también las pruebas que no tienen que ver con Web Push.
- **Que cada servidor sin cuentas edite su copia.** Una copia canónica no se edita: `verificar.py`
  la reporta, y cada repositorio repetiría el arreglo.
