# ADR-0328 · Una PWA en uso avisa de la versión nueva, y no se recarga sola

- **Estado:** Aceptada el 2026-12-24 por el desarrollador. Se eligió al construirlo *(propuesta)*: que
  `navigator.userActivation` diga si alguien tocó la página
- **Fecha:** 2026-12-24
- **Alcance:** «Web» de [`plataformas/flutter.md`](../plataformas/flutter.md)

## Contexto

La PWA se recargaba al volver a su pestaña si el servidor tenía otra versión. En posta, un empleado que
llena una entrega, cambia a otra app y vuelve, perdía lo escrito si se había publicado una versión en ese
rato.

## Decisión

1. Si nadie ha tocado la página, se recarga sola: no hay nada que perder.
2. Si ya la tocaron, muestra un aviso con el botón que la recarga. El aviso se queda hasta que lo
   presionen, y no tapa la app.

## Consecuencias

- Una PWA puede seguir un rato con la versión anterior contra el servidor nuevo, si nadie presiona el
  botón.
- banditore recarga siempre, en `version_reload.dart`, y le falta este cambio.
- La web en SvelteKit no cambia: recarga al navegar a otra página, cuando la que se deja ya se pierde.

## Descartado

- **Esperar a que no haya nada escrito, sin avisar:** cada pantalla tendría que decir si tiene algo
  escrito, y la que lo olvide lo pierde.
- **Preguntar con un diálogo:** interrumpe a quien está atendiendo a alguien.
