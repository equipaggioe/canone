# ADR-0327 · Un cliente que se instala llama al servidor de la variable `DOMAIN`, fijado al compilarlo

- **Estado:** Aceptada el 2026-12-24 por el desarrollador, en su punto 1. Se eligió al construirlo
  *(propuesta)*: que `release.yml` escriba `environment.py` completo, y que no se lea del entorno
- **Fecha:** 2026-12-24
- **Alcance:** «Distribución» de [`plataformas/transversal.md`](../plataformas/transversal.md),
  [`plataformas/qt.md`](../plataformas/qt.md), [`plataformas/flutter.md`](../plataformas/flutter.md) y
  `plantilla/.github/workflows/release.yml`

## Contexto

La plantilla ya compilaba la PWA de una app de Flutter para el dominio de la variable `DOMAIN` del
repositorio, tomada de banditore. Los demás instalables no tenían regla: el job `mobile` no pasaba
`API_BASE_URL`, y la app no arranca sin ella; el programa de escritorio de posta se publicaba con
`http://localhost:5173`, y presenze y servizio leen `SERVER_URL` del entorno.

## Decisión

1. Todo cliente que se instala, y toda PWA, toma su servidor de `DOMAIN` al compilarse, y `release.yml`
   falla sin ella.
2. Una app de Flutter lo recibe por `--dart-define=API_BASE_URL`, también en Android y en iOS.
3. Un programa de Qt lo tiene en `SERVER_URL`, de `src/app/services/environment.py`. En git es el
   local, y `release.yml` escribe el del dominio antes de instalar la app.

## Consecuencias

- Un instalable sirve para un solo servidor. Para probar contra otra máquina se compila otro.
- presenze y servizio leen la dirección del entorno, y les falta este cambio.
- Kotlin y Flet siguen en
  [04-origen-del-servidor-en-un-instalable.md](../pendientes/04-origen-del-servidor-en-un-instalable.md).

## Descartado

- **Una variable de entorno en la computadora del usuario:** alguien tiene que ponerla en cada una, y sin
  ella el programa no arranca.
- **Que el usuario escriba la dirección:** quien instala el programa no la conoce, y una mal escrita
  manda sus credenciales a otro lado.
- **El dominio de producción escrito en el código:** al desarrollar se llamaría al servidor real.
