# ADR-0342 · El nombre de un job es su clave

- **Estado:** Aceptada el 2026-12-28 por el desarrollador
- **Fecha:** 2026-12-28
- **Alcance:** «CI» de [`repositorio.md`](../repositorio.md) y `scripts/verificar.py`

## Contexto

Un job que un repositorio agregaba a los de la plantilla llevaba `name:` con lo que hace, en español, para que
Consola lo mostrara. Los de la plantilla no lo llevaban, y Consola los traducía. Así un job tenía dos nombres, y
el de un repositorio solo se podía leer en un idioma.

## Decisión

1. Un job no lleva `name:`. Se nombra por su clave en todas partes, y no se traduce: es parte del código, como el
   nombre de una rama.
2. `verificar.py` falla si un job de `ci.yml` o de `release.yml` lo lleva.

## Consecuencias

- La clave tiene que decir por sí sola lo que hace el job.
- Un repositorio que todavía lo lleva falla en su job `canone` hasta quitarlo.

## Descartado

- **`name:` en todos los jobs:** un solo idioma, y otro texto que mantener junto a la clave.
- **Traducir en Consola también los de cada repositorio:** agregar un job a un repositorio obligaría a cambiar Consola.
