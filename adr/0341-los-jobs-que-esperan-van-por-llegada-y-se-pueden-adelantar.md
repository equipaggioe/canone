# ADR-0341 · Los jobs que esperan van por llegada, y una corrida se puede adelantar

- **Estado:** Aceptada. El desarrollador pidió el 2026-12-27 poder cambiar el orden de los jobs que esperan
  en los runners propios. Se eligió al construirlo *(propuesta)*: el orden por llegada y la forma de `first`
- **Fecha:** 2026-12-27
- **Alcance:** «Jobs a la vez» de [`runner.md`](../plataformas/runner.md), `runner.py` y `runner.ps1`

## Contexto

Cada job que esperaba un lugar de la máquina probaba a tomarlo cada cinco segundos, y lo tomaba el que
probaba primero: el orden era al azar. GitHub no ofrece cambiar el orden de su cola, y para él un job que
espera un lugar ya corre.

## Decisión

1. Un job que espera deja en `_slots/` un archivo con su corrida, y solo toma lugar el que sigue: primero
   las corridas adelantadas, en su orden, y después por llegada.
2. `first` recibe los ids de las corridas y los pone delante de los que ya había.
3. La lista de adelantadas está fuera de `_slots/`, en una carpeta que un job no puede escribir.

## Consecuencias

- Una máquina preparada antes no ordena hasta correr `prepare` otra vez: `first` se detiene y lo dice.
- Los jobs de un mismo repositorio siguen en el orden de GitHub: su único runner toma uno a la vez.

## Descartado

- **Cancelar y volver a correr los demás:** pierde lo que ya hizo cada corrida, y los que vuelven compiten
  otra vez por el lugar.
- **Una prioridad fija por repositorio:** lo urgente cambia cada vez.
