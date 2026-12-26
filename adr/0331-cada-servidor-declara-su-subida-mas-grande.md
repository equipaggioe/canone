# ADR-0331 · Cada servidor declara su subida más grande, y Caddy la deja pasar

- **Estado:** Aceptada el 2026-12-24 por el desarrollador. El punto 3 lo reemplaza el
  [ADR-0336](0336-lo-que-declara-una-version-viaja-en-su-release-y-lo-aplica-deploy-py.md)
- **Fecha:** 2026-12-24
- **Alcance:** «Caddy» de [`plataformas/despliegue.md`](../plataformas/despliegue.md) y `install.py`

## Contexto

Caddy cortaba en 10 MB toda petición `multipart/form-data`, en todo producto. Vettore es una mensajería:
su servidor, su web y su app admiten adjuntos de 50 MB. En una máquina simulada, el 2026-12-24, un adjunto
de 9 MB llegó al servidor y uno de 11 MB recibió 413 de Caddy.

`fastapi.md` ya pide que cada recurso fije el máximo de su archivo: el límite de Caddy contradecía, sin que
nada lo dijera, al de un recurso mayor.

## Decisión

1. El límite de `multipart/form-data` sigue en 10 MB si el servidor no declara otro.
2. Un servidor que recibe archivos más grandes declara `UPLOAD_MB` en `config.py`, junto a `Settings` y
   fuera de la clase, porque no cambia entre despliegues.
3. `install.py --upload <MB>` escribe ese límite en el sitio de la app, y falla con un valor de 10 o menos.
4. El límite de las demás peticiones sigue en 1 MB.

## Consecuencias

- El límite vale para toda ruta de `/api/*`: un recurso chico recibe hasta `UPLOAD_MB` antes de que el
  servidor lo corte con el suyo.
- Cambiar la constante pide volver a correr `install.py`.
- Nada comprueba que `UPLOAD_MB` alcance para el máximo de cada recurso: lo comprueba el repositorio.

## Descartado

- **Subir el límite para todos los productos:** los que suben fotos no lo necesitan, y cada petición puede
  ocupar ese disco antes de que el servidor la rechace.
- **Bajar vettore a 10 MB:** casi ningún video entra sin recomprimirlo.
- **Una credencial de `Settings`:** el valor sale del código, y sería igual en todo despliegue.
