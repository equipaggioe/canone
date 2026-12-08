# ADR-0277 · Un paquete de `packages/` se llama como su carpeta

- **Estado:** Aceptada el 2026-12-08 por el desarrollador.
- **Fecha:** 2026-12-08
- **Alcance:** `python.md`

## Contexto

`python.md` llama `app` al paquete de toda pieza: los archivos canónicos llevan `from app...` y se
copian sin editar a cada repositorio, así que el nombre tiene que ser el mismo en todos. La guía de
empaquetado de PyPA llama a la carpeta del código como el proyecto, y dice que es solo una
convención. Un paquete de `packages/`, como `packages/chain/` de percorso, se instala en el entorno
de la pieza que lo importa: llamado `app`, choca con el `app` de esa pieza.

## Decisión

1. Una pieza llama `app` a su paquete.
2. Un paquete de `packages/` se llama como su carpeta, como pide la guía de PyPA.

## Consecuencias

- Los archivos canónicos siguen siendo idénticos en todas las piezas.
- Una pieza importa un paquete de `packages/` por su nombre, como `import chain`.

## Descartado

- **Nombrar cada paquete como su proyecto, también las piezas** (`percorso_server`): sigue la guía
  en todas partes, pero los archivos canónicos ya no podrían copiarse sin editar.
