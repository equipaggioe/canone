# ADR-0344 · Un valor que es un archivo se guarda por su contenido, no por su ruta

- **Estado:** Aceptada el 2026-12-29 por el desarrollador. La excepción de la llave SSH es *(propuesta)*
- **Fecha:** 2026-12-29
- **Alcance:** «Configuración de cada despliegue» del [`README.md`](../README.md#configuración-de-cada-despliegue)

## Contexto

Canone decía cómo recibe cada valor y dejaba a quien despliega dónde guardarlo. Cada repositorio guardaba
sus archivos secretos a su manera: Firebase dentro de la configuración y también suelto, la llave de Android
en un `.jks` suelto, y un certificado por su ruta.

## Decisión

1. Los valores de un repositorio, también los que son archivos, se guardan juntos en un solo lugar.
2. Un JSON va en una línea, y cualquier otro archivo, en base64.
3. Si hay uno por pieza, es un solo valor con una entrada por pieza.
4. No quedan rutas ni copias sueltas: el archivo existe solo mientras corre el programa que lo necesita.
5. *(propuesta)* La llave SSH queda en `~/.ssh`, y se guarda su nombre: los programas la leen de ahí.

## Consecuencias

- Respaldar o cifrar ese único lugar cubre todos los secretos de un repositorio.
- Un archivo en base64 ocupa un tercio más y no se puede leer a simple vista.

## Descartado

- **Una carpeta de archivos por repositorio, con su ruta en la configuración:** son dos lugares que respaldar
  y cifrar, y una ruta se rompe al mover la carpeta.
