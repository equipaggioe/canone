# ADR-0321 · La mínima de una pieza es la versión de un release publicado

- **Estado:** Aceptada el 2026-12-23 por el usuario, al elegir para vettore que la mínima se elija entre las versiones publicadas y que la regla vaya en Canone.
- **Fecha:** 2026-12-23
- **Alcance:** [`plataformas/transversal.md`](../plataformas/transversal.md), «Versión mínima de cliente»

## Contexto

La configuración del servidor guarda la mínima de cada pieza, y quien despliega la escribe. Nada decía cuál puede ser. Una mínima mayor que todas las versiones publicadas corta a toda la app, y la app no tiene a qué actualizar: la versión que el aviso ofrece también queda por debajo de la mínima.

## Decisión

1. La mínima de una pieza es la versión de un release ya publicado.
2. Consola la elige entre los releases firmados y corta antes de cargar una que no lo es.

## Consecuencias

- Con otra herramienta que Consola, la regla no tiene comprobación.
- Una app de iOS puede tener un release publicado cuya versión la App Store todavía no aprobó: la regla no lo cubre.

## Descartado

- **Que el servidor rechace una mínima mayor que la versión publicada:** el servidor no sabe qué versiones hay publicadas, y con una mínima mala no arrancaría, en vez de cortar a la app.
- **Que el panel del producto avise cuando la mínima supera la publicada:** el aviso llega con la app ya cortada.
