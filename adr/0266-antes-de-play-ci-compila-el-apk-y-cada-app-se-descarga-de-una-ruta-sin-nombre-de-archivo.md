# ADR-0266 · Antes de Play, CI compila el APK, y cada app se descarga de una ruta sin nombre de archivo

- **Estado:** Aceptada el 2026-12-03 por el desarrollador: mientras una app no está en Google
  Play se descarga igual desde el dominio, y cada app tiene una ruta sin el nombre de su archivo,
  `/downloads/` si es la única y `/downloads/<nombre>` si hay varias. Los puntos marcados
  *(propuesta)* se eligieron al construirlo, sin preguntar.
  En el punto 3, de dónde salen las apps lo reemplaza el
  [ADR-0336](0336-lo-que-declara-una-version-viaja-en-su-release-y-lo-aplica-deploy-py.md)
- **Fecha:** 2026-12-03
- **Alcance:** «Distribución» de [`plataformas/transversal.md`](../plataformas/transversal.md),
  «Caddy» y «Versiones» de [`plataformas/despliegue.md`](../plataformas/despliegue.md);
  `install.py` de `plantilla/infra/`; `release.yml` de `plantilla/.github/workflows/`;
  `scripts/infra/caddy.sh`, `scripts/infra/install.sh` y `scripts/verificar.py`

## Contexto

La plantilla de `release.yml` subía cada app de Android a la pista interna de Play con
`scripts/play.py` desde el primer tag, y adjuntaba el APK universal que genera Play. Eso falla en
una app que todavía no tiene versión en Play, que recibe la primera solo a mano en Play Console.
banditore compilaba el APK con la llave de subida, desde su `release.yml`, para probar las apps
antes de llevarlas a Play, y lo servía en `/downloads/<pieza>.apk`.

El desarrollador quiere esa descarga en una ruta que se sepa sin conocer el nombre del archivo.

## Decisión

1. Hasta su primera versión en Play, CI compila cada app de Android también como APK, firmado con
   la llave de subida, y adjunta al release el APK, `<pieza>.apk`, y el AAB, `<pieza>.aab`, que se
   sube a mano en Play Console. Después, sube a Play con `scripts/play.py`.
2. *(propuesta)* La variable de GitHub Actions `PLAY_<PIEZA>`, con `true` o `false`, dice si la
   app ya tiene su primera versión en Play. `verificar.py --variables` falla si falta o si vale
   otra cosa, como con `RELEASE_<PIEZA>_<PLATAFORMA>`.
3. Cada app que `install.py` recibe en `--mobile` se descarga de `/downloads/<nombre>`, con el
   nombre de `mobile-<nombre>`, y la única app, también de `/downloads/`.
4. *(propuesta)* Esas rutas redirigen a `/downloads/<pieza>.apk`: el archivo se guarda con su
   nombre, y la ruta fija del APK sigue sirviendo.

## Consecuencias

- `/downloads/` de un producto con una sola app lleva a su APK; con varias, responde 404.
- Una app `mobile` junto a otras `mobile-<nombre>` no tiene ruta corta.
- Un repositorio con apps de Android declara `PLAY_<PIEZA>` en `false` hasta subir la primera
  versión, y la pasa a `true` cuando la sube.
- Quien instala el APK compilado antes de Play lo desinstala cuando la app llega a Play: Play la
  firma con su llave, distinta de la de subida.

## Descartado

- **La ruta en la landing:** la descarga de desarrollo queda fuera de la página pública.
- **Decidir por la ausencia del secreto `PLAY_SERVICE_ACCOUNT`:** la cuenta de servicio es de la
  cuenta de desarrollador, no de cada app, y existe antes de que una app tenga su primera versión.
- **Servir el APK en `/downloads/<nombre>` sin redirigir:** el navegador lo guardaría con el
  nombre de la ruta, sin la extensión `.apk`.
