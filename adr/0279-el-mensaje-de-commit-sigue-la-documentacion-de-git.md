# ADR-0279 · El mensaje de commit sigue la documentación de Git

- **Estado:** Aceptada el 2026-12-08 por el desarrollador, que pidió seguir la literatura.
- **Fecha:** 2026-12-08
- **Alcance:** `repositorio.md`

## Contexto

`repositorio.md` pedía un mensaje en imperativo, en una línea, con un cuerpo de dos o tres líneas
solo para el porqué. Los repositorios escribían una sola línea larga, en tercera persona, con el
qué, el porqué y las pruebas. La documentación de Git (SubmittingPatches y la discusión de
`git commit`, en la 2.56.1) pide un título de hasta 50 caracteres sin punto final, una línea en
blanco, el cambio en imperativo y un cuerpo que explique el problema, por qué la solución es mejor
y lo descartado.

## Decisión

1. `repositorio.md` adopta esas reglas de Git, con su origen.
2. El cuerpo no tiene un largo fijo: lo que pide Git que explique decide cuánto mide.

## Consecuencias

- `git log --oneline` muestra títulos completos, y el porqué queda en el cuerpo.

## Descartado

- **El prefijo `area:` del título:** Git lo da como costumbre de su proyecto, no como regla.
