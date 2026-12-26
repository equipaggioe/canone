# ADR-0263 · En `/etc/caddy/sites/` quedan solo los sitios de la última corrida de `install.py`

- **Estado:** Aceptada el 2026-12-03 por el desarrollador: lo que una corrida anterior dejó en
  `/etc/caddy/sites/` con el nombre de la app y la corrida de ahora no escribe se borra. El punto
  marcado *(propuesta)* se eligió al construirlo, sin preguntar.
  En el punto 1, quién borra y escribe los sitios lo reemplaza el
  [ADR-0336](0336-lo-que-declara-una-version-viaja-en-su-release-y-lo-aplica-deploy-py.md)
- **Fecha:** 2026-12-03
- **Alcance:** «Proyecto» y «Caddy» de [`plataformas/despliegue.md`](../plataformas/despliegue.md);
  `install.py` de `plantilla/infra/`; `scripts/infra/install.sh`

## Contexto

El 2026-12-03, `banditore.equipaggio.net` respondía 521 de Cloudflare: Caddy estaba detenido.
`caddy validate` sobre la configuración de la máquina falló en dos sitios que había dejado el
`install.py` anterior al [ADR-0262](0262-cada-superficie-tiene-su-ruta-en-el-dominio-y-la-web-y-el-panel-comparten-la-sesion.md),
`banditore-landing.caddy` y `banditore-panel.caddy`, en `sites/` y no en `sites/banditore/`.
Importaban el snippet `surface`, que el `Caddyfile` nuevo ya no tiene, y Caddy 2.11.9 rechaza toda
la configuración si un `import` no encuentra su snippet.

`install.py` hacía `systemctl reload caddy.service`. El reload falló sin cambiar la configuración
en memoria, y Caddy siguió sirviendo la anterior hasta que el reinicio automático de las 04:00 lo
arrancó con la del disco y no pudo. `reload` falla además sobre una unidad detenida, así que volver
a correr `install.py` tampoco lo arrancaba.

`install.py` ya vaciaba y volvía a escribir `sites/<app>/` en cada corrida (ADR-0262, punto 7),
pero no tocaba lo que quedaba fuera de esa carpeta.

## Decisión

1. Antes de escribir los sitios, `install.py` borra de `/etc/caddy/sites/` todo lo que lleva el
   nombre de la app: `<app>`, `<app>.<sufijo>` y `<app>-<nombre>`, archivos o carpetas. Es la misma
   regla con que `uninstall.py` reconoce lo suyo, y un sitio de otro nombre queda.
2. *(propuesta)* `install.py` termina con `systemctl reload-or-restart caddy.service`: arranca un
   Caddy detenido con los sitios nuevos.

## Consecuencias

- Un sitio escrito a mano en `sites/` con el nombre de la app no sobrevive a la siguiente corrida
  de `install.py`.
- Un cambio en la forma de los sitios no necesita una migración en la máquina: la corrida que lo
  trae borra lo de la forma anterior.
- `install.sh` siembra un sitio viejo que impide arrancar Caddy, lo detiene y comprueba que
  `install.py` lo borra, lo vuelve a arrancar y deja el sitio de otra app.

## Descartado

- **Borrar solo los dos archivos de la forma anterior al ADR-0262:** arregla esta máquina y deja el
  mismo problema para el próximo cambio de forma.
- **Que `uninstall.py` limpie antes de instalar:** borra también la base, las credenciales y las
  cuentas de la app.
- **Dejar `reload`:** un Caddy que un sitio roto dejó detenido sigue detenido después de corregir
  el sitio.
