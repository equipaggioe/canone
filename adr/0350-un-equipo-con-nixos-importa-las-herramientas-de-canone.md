# ADR-0350 · Un equipo con NixOS importa las herramientas de Canone

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-29 el reparto: Canone da las herramientas, su repositorio
  `nixos` las importa y Consola aplica la configuración. Se eligió al construirlo *(propuesta)*: los puntos 3 a 6. El punto 2 y el reparto los
  reemplaza el [ADR-0354](0354-setup-sh-agrega-las-herramientas-a-un-nixos-sin-tocar-su-configuracion.md)
- **Fecha:** 2026-12-29
- **Alcance:** «NixOS» de `equipo.md`, `plantilla/equipo/setup.nix`, «Equipo» de `stack.md`, `verificar.py`,
  `scripts/infra/equipo.sh` y `equipo.yml`

## Contexto

El desarrollador se muda a NixOS en febrero de 2027, y ya tiene un repositorio con la configuración de su equipo.
`setup.ps1` es para Windows. En NixOS las herramientas se declaran, y un programa compilado para cualquier Linux no abre
sin `nix-ld`.

## Decisión

1. `setup.nix` es un módulo de NixOS con las herramientas de `equipo.md`, en las versiones de `stack.md`.
2. La configuración del equipo lo importa. Ningún programa escribe en ella.
3. Las herramientas con una versión exacta en `stack.md` salen del archivo de su publicador, con su SHA-256, y no de
   NixOS. Git, OpenSSH, Python, PostgreSQL y PostGIS son los de NixOS.
4. El SDK de Android y Flutter los baja un servicio, a la carpeta de la cuenta.
5. `nix-ld` va encendido, y uv usa solo el Python que él baja.
6. NixOS es el 26.11, el último estable, como pide `stack.md` a lo que entra nuevo.

## Consecuencias

- El equipo queda completo con la instalación del sistema, sin un paso después. La primera vez, el servicio baja unos 2 GB
  y necesita red.
- Subir una versión en `stack.md` pide cambiarla en `setup.ps1` y en `setup.nix`, con sus dos SHA-256.
- NixOS publica una versión cada seis meses y corrige la anterior un mes más: subirla toca `stack.md`.

## Descartado

- **Las herramientas de NixOS:** el 26.11 trae Node 26.15.1, pnpm 12.9.0 y restic 0.20.0, que no son los de `stack.md`.
- **El SDK de Android y Flutter en el sistema:** quedan de solo lectura, y Gradle y Flutter escriben en su carpeta.
- **Que Consola escriba la configuración:** el equipo tendría dos dueños.
