# ADR-0354 · `setup.sh` agrega las herramientas a un NixOS sin tocar su configuración

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-30 los puntos 1 a 3, y que VS Code
  entra. Se eligió al construirlo *(propuesta)*: los puntos 4 a 8
- **Fecha:** 2026-12-30
- **Alcance:** «NixOS» de `equipo.md`, `plantilla/equipo/setup.sh`, `setup.nix`, `scripts/infra/equipo.sh` y `equipo.yml`

## Contexto

El [ADR-0350](0350-un-equipo-con-nixos-importa-las-herramientas-de-canone.md) hacía que la configuración del equipo
importara `setup.nix`. Un equipo que no es para desarrollar usaría la misma configuración y tendría las herramientas, y
Windows y NixOS se preparaban de dos maneras. La configuración y Canone están en un disco aparte, que sobrevive a
reinstalar el sistema: nada se baja de GitHub.

## Decisión

1. Un equipo con NixOS se prepara como uno con Windows: se instala el sistema, y después se corre un programa de Canone.
2. La configuración del equipo no nombra a Canone. `setup.sh` escribe otro flake, que la amplía con `extendModules`.
3. Ese flake está en `/etc/nixos/`, donde `nixos-rebuild` busca si no se le dice otro.
4. VS Code es el de NixOS, y vale cualquier versión.
5. Un `flake.nix` de otro en `/etc/nixos/` detiene el programa.
6. El equipo es el del nombre del sistema, y la cuenta, la que llama a `sudo`.
7. Las carpetas entran con `path:`. Con `git+file:`, `root` no lee un repositorio de otra cuenta.
8. `status` compara con las versiones de la carpeta de Canone: con las de la última instalación, una versión nueva en
   `stack.md` se vería como `ok`.

## Consecuencias

- Aplicar la configuración con `nixos-rebuild switch --flake <su carpeta>` quita las herramientas del sistema, hasta
  volver a correr `setup.sh`. Android, Flutter y las bases de PostgreSQL quedan en el disco.
- `path:` copia la carpeta entera al almacén de Nix, que lee cualquier cuenta. Por eso el flake nombra
  `plantilla/equipo/` y no todo Canone, y la configuración del equipo no lleva secretos.
- La ruta de las carpetas no lleva espacios ni acentos.

## Descartado

- **Que la configuración importe `setup.nix`:** la ata a Canone, también en un equipo que no es para desarrollar.
- **Que `setup.sh` agregue la línea a la configuración:** ese archivo tendría dos dueños.
- **`nix profile`, sin tocar el sistema:** no enciende PostgreSQL ni `nix-ld`.
