# Cómo recibe una app en Kotlin o en Flet la dirección de su servidor

Tema pendiente: **sin decidir**.

## Estado (verificado 2026-12-24)

Un cliente que se instala llama al servidor de la variable `DOMAIN` del repositorio, que `release.yml` pone al compilarlo («Distribución» de [transversal.md](../plataformas/transversal.md#distribución), [ADR-0327](../adr/0327-un-cliente-que-se-instala-llama-al-servidor-de-domain.md)). Cómo la recibe está en [flutter.md](../plataformas/flutter.md#openapi-y-clientes) y en [qt.md](../plataformas/qt.md#entrega).

Falta en [android.md](../plataformas/android.md) y en [flet.md](../plataformas/flet.md): los jobs `android`, `flet-mobile` y `flet-ios` de la plantilla no la pasan.

## Qué hay que decidir

- Dónde la guarda una app en Kotlin: un campo de `BuildConfig` que llena Gradle, u otro archivo.
- Cómo la recibe una app en Flet, que `flet build` empaqueta con su código tal cual.

## Cuándo se retoma

Antes de que un repositorio publique una app en Kotlin o en Flet que llame a su servidor.
