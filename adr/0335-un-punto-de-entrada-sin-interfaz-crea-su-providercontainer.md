# ADR-0335 · Un punto de entrada sin interfaz crea su `ProviderContainer`

- **Estado:** Aceptada el 2026-12-26 por el desarrollador
- **Fecha:** 2026-12-26
- **Alcance:** «Estado» de [`plataformas/flutter.md`](../plataformas/flutter.md#estado)

## Contexto

`flutter.md` pedía un `ProviderScope` en la raíz y prohibía `ProviderContainer`, como la documentación de
Riverpod para una app de Flutter. La app de vettore tiene cinco puntos de entrada que corren sin interfaz: el
push, la geocerca, la ubicación, la captura y la ventana de iOS. Su `main()` también corre sin interfaz cuando
una llamada levanta la app. Todos usan la sesión, que vive en un repositorio, y un repositorio es un provider.

## Decisión

1. Un punto de entrada que puede correr sin interfaz crea un solo `ProviderContainer`, con el `retry` y los
   `overrides` de la app.
2. Si después muestra la interfaz, la raíz recibe ese contenedor con `UncontrolledProviderScope`.
3. Toda otra app sigue con `ProviderScope`.

## Consecuencias

- Los repositorios se escriben una vez, y los usan la interfaz y lo que corre sin ella.
- Cada isolate tiene su contenedor: el estado en memoria de uno no lo ve otro.
- `missing_provider_scope` de riverpod_lint acepta los dos en la raíz. Que un punto de entrada cree un solo
  contenedor no lo comprueba ninguna herramienta.

## Descartado

- **Repositorios fuera de Riverpod para lo que corre sin interfaz:** la misma lógica se escribe dos veces.
- **`runApp` con una interfaz vacía para tener un `ProviderScope`:** un isolate sin vista no tiene qué dibujar.
