# ADR-0355 · En un NixOS también se eligen las herramientas

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-31 el punto 1. Se eligió al construirlo *(propuesta)*: los
  puntos 2 a 5
- **Fecha:** 2026-12-31
- **Alcance:** «NixOS» de `equipo.md`, `plantilla/equipo/setup.sh`, `setup.nix` y `scripts/infra/equipo.sh`

## Contexto

`setup.ps1` instala las herramientas que se le nombran, y `setup.sh` las instalaba siempre todas
([ADR-0354](0354-setup-sh-agrega-las-herramientas-a-un-nixos-sin-tocar-su-configuracion.md)). NixOS aplica su
configuración completa, pero qué herramientas van en ella se puede elegir.

## Decisión

1. `setup.sh install --tools` elige las herramientas, como `setup.ps1 install -Tools`. Sin `--tools`, van todas.
2. Las elegidas se agregan a las que el equipo ya tiene, que el programa guarda en su flake.
3. Las que el equipo ya tiene se actualizan todas en cada `install`, y con `--tools` vacío solo se hace eso y se aplica
   la configuración.
4. Con una herramienta van las que necesita: PostgreSQL con PostGIS, Node con pnpm, el JDK con Android y Git con Flutter.
5. `--android` y `--flutter` dicen sus carpetas, y el programa las recuerda.

## Consecuencias

- Una herramienta que Canone suma no llega sola a un equipo que ya se preparó: sale como `missing`, y se elige.
- `setup.sh` no quita herramientas, como `setup.ps1`.
- `nix-ld` y `UV_PYTHON_PREFERENCE` van siempre: los usa lo que baja cualquier proyecto.

## Descartado

- **Dejar una herramienta en su versión anterior mientras las demás se actualizan:** cada una saldría de una copia
  distinta de Canone, y el equipo tendría que guardarlas.
