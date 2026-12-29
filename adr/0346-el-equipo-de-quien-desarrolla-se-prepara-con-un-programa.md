# ADR-0346 · El equipo de quien desarrolla se prepara con un programa de Canone

- **Estado:** Aceptada. El desarrollador confirmó el 2026-12-29 que un solo programa prepara el equipo, con
  todas sus herramientas. Se eligió al construirlo *(propuesta)*: los puntos 3 a 6
- **Fecha:** 2026-12-29
- **Alcance:** `equipo.md`, `plantilla/equipo/setup.ps1`, «Equipo» de `stack.md`, `verificar.py` y `equipo.yml`

## Contexto

La máquina de una aplicación, un runner y la máquina de pruebas tienen su programa. La PC de quien desarrolla
no lo tenía: Consola instalaba el SDK de Android y Flutter, y lo demás se instalaba a mano. El 2026-12-29, en
el equipo donde se desarrolla, `setup.ps1 status` encontró Node 22.19.0 en lugar de 26.13.1, el JDK 21.0.8 en
lugar de 25.0.5 y las herramientas de Android 20.0 en lugar de 23.0, sin que nada lo dijera.

## Decisión

1. `setup.ps1` de `plantilla/equipo/` instala todas las herramientas del equipo, en la versión de `stack.md`.
   Ningún otro programa instala una.
2. `status` dice cómo está cada una sin cambiar nada, para que quien lo corre muestre qué falta.
3. Cada archivo sale de la página de su publicador, con su SHA-256 en el programa, como en `runner.ps1` y
   `setup.sh`.
4. Python y PostgreSQL se comparan por su serie. Un PostgreSQL de la serie no se toca.
5. Un JDK anterior no se desinstala: sale del `PATH` y de `JAVA_HOME`.
6. El administrador se pide una vez, para las herramientas de la máquina juntas. Lo demás corre con la cuenta
   del usuario.

## Consecuencias

- Subir una versión en `stack.md` pide cambiarla en `setup.ps1`, con su SHA-256: `verificar.py --canone` falla
  hasta que coinciden.
- OSGeo quita de su carpeta el instalador de PostGIS cuando publica otro: la dirección deja de servir y el
  programa lo dice.
- `sdkmanager` y `android` de las herramientas 23.0 escriben los paquetes con `/` y en columnas de ancho fijo.
  Un programa que lea el formato anterior, con `;` y `|`, no los encuentra.
- Un equipo con Linux no tiene programa todavía. NixOS, el que piensa usar el desarrollador, se prepara con un
  archivo de configuración y no con descargas: muchos programas ya compilados no arrancan en él.

## Descartado

- **`winget`:** no tiene rest-server, Flutter ni las herramientas de Android, y el 2026-12-29 no tenía Node
  26.13.1. Habría dos mecanismos.
- **Instalar cada herramienta con la acción que la necesita:** nadie ve qué tiene el equipo, y las versiones se
  separan sin aviso.
- **Que Consola las instale con código propio:** el equipo se prepararía solo con Consola, y las versiones
  estarían en dos lugares.
