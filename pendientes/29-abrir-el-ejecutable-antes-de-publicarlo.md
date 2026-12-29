# Abrir el ejecutable antes de publicarlo

Tema pendiente: **sin decidir**. Lo abrió percorso el 2026-12-29: su `.exe` de `v0.1.10` pasó el build
y no abría en ningún equipo.

## Estado (verificado 2026-12-29)

El job `desktop` de [release.yml](../plantilla/.github/workflows/release.yml) construye con
`pyside6-deploy` y sube el archivo sin abrirlo. Las pruebas de `ci.yml` corren sobre el código, no
sobre el ejecutable: lo que falta o sobra dentro de él no lo ve nadie hasta que alguien lo abre.

- En percorso, el `.exe` se cerraba a los 2 segundos con «cannot import name 'Codes' from
  'chain.engine'». Llevaba una copia vieja de `packages/chain`: uv decide si vuelve a armar un paquete
  de una carpeta por la fecha de su `pyproject.toml`, y un runner propio guarda la caché entre builds.
  Se reprodujo con uv 0.13.10. percorso lo corrigió con `cache-keys` en el `pyproject.toml` del
  paquete.
- consola y posta publican el escritorio para Windows con el mismo paso, y tampoco lo abren. servizio,
  con `flet build`, tampoco. No se sabe de otro ejecutable roto.
- presenze tiene un paquete propio en `packages/` que usa su escritorio, sin `cache-keys` revisado.

## Qué hay que decidir

1. Cómo dice la app que abrió bien. Que el proceso siga vivo unos segundos ya detecta el caso de
   percorso; un argumento que abre la ventana, comprueba y sale con código 0 detecta más, y es código
   de cada app.
2. Si corre sin escritorio. Un runner propio de Windows es un servicio, sin sesión gráfica: falta
   comprobar si la app abre ahí, o si pide `QT_QPA_PLATFORM=offscreen` y que el ejecutable lleve ese
   plugin.
3. Qué hace la app al abrirse en el job: percorso baja Chromium la primera vez, y una app con servidor
   lo llama.
4. Si vale también para Flet y para Java, y en qué sistemas.
5. Si [python.md](../plataformas/python.md) pide `cache-keys` en todo paquete de `packages/`. Es la
   causa, y abrir el ejecutable solo la detecta.

## Propuesta, sin confirmar

Un paso del job, después de construir y antes de subir, que abre el ejecutable y falla si se cierra
solo, con lo que escribió en su salida de error. Y `cache-keys` en los paquetes propios. Cambian
«Entrega» de [qt.md](../plataformas/qt.md#entrega) y la plantilla de `release.yml`; después se lleva a
percorso, también a `desktop-build.yml`, a consola y a posta.
