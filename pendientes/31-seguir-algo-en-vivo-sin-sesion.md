# Seguir algo en vivo sin una sesión

Tema pendiente: **resuelto en Consegne, sin regla en Canone**. Lo abrió Consegne el 2026-12-29.

## Estado (verificado 2026-12-29)

En Consegne, el comprador sigue su envío desde un enlace: ve el estado y al repartidor en el mapa, y no tiene
cuenta. Canone no dice cómo se hace:

- «WebSocket» de [fastapi.md](../plataformas/fastapi.md#websocket) y de
  [transversal.md](../plataformas/transversal.md#websocket) es el de una cuenta: `GET /api/websocket` pide su
  sesión, y sus límites y sus avisos van por cuenta.
- Ninguna página habla de una pantalla que vuelve a pedir su estado cada pocos segundos.

Consegne tenía un WebSocket propio, con el token del enlace como clave y las conexiones en la memoria del
proceso: funcionaba con un solo proceso y repetía aparte los límites del de Canone. Lo cambió por consultas (su
ADR-0039): la página lee `GET /api/public/tracking/{token}` cada 5 s mientras está visible, y deja de hacerlo
cuando el envío termina.

posta también da un enlace de seguimiento (su ADR-0003). No se revisó si su página se actualiza sola.

## Qué se propone

Lo que se sigue sin sesión se consulta por REST, y el WebSocket queda para las cuentas:

1. La página repite el mismo `GET` que la abre, mientras está visible (`document.visibilityState`), y al volver a
   ser visible lo pide en el momento.
2. El intervalo es el del dato que más seguido cambia. Para una posición son 5 s, el mínimo entre dos lecturas de
   «Ubicación del dispositivo».
3. Una consulta no empieza antes de que termine la anterior, y ante un error espera como en «Reintentos».
4. Deja de consultar cuando lo que sigue terminó, o con un 404 o un 410.

## Qué hay que decidir

- Si se acepta, y si va en `transversal.md` o en `sveltekit.md`.
- Si la ruta lleva un límite de peticiones por enlace o por IP. En Consegne hoy no lleva.
- Cuándo deja de alcanzar. Cada página abierta son 12 peticiones por minuto; no se midió la carga.
