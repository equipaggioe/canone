# ADR-0334 · Lo que el usuario cambia va por la API, y un cliente abre un solo WebSocket

- **Estado:** Aceptada el 2026-12-26 por el desarrollador
- **Fecha:** 2026-12-26
- **Alcance:** «WebSocket» de [`plataformas/transversal.md`](../plataformas/transversal.md#websocket)

## Contexto

Canone definía el formato del WebSocket, su reconexión y sus límites, pero no qué va por él ni cuánto vive. Los dos
productos con chat lo resolvieron distinto. Vettore manda cada mensaje por la API y abre la conexión en el layout de
la sesión. Concordia lo manda por el WebSocket, y la conexión vive en la pantalla de la conversación.

Un mensaje es un recurso que el usuario crea, y [«Reintentos»](../plataformas/transversal.md#reintentos) ya pide
crearlo por `PUT` con el uuid del cliente. Por el WebSocket haría falta otro contrato de confirmación, de error y de
reintento, solo para él.

Discord recomienda la API para la mayoría de las operaciones y deja su WebSocket para recibir
([Gateway](https://docs.discord.com/developers/events/gateway)). Matrix manda cada evento por `PUT`, con un
identificador del cliente que distingue un reintento de un envío nuevo
([Transaction identifiers](https://spec.matrix.org/v1.16/client-server-api/#transaction-identifiers)).

## Decisión

1. Lo que el usuario crea o cambia va por la API. Por el WebSocket, el servidor avisa, y el cliente manda solo lo que
   no se guarda.
2. Un cliente abre una sola conexión, que comparten sus pantallas.

## Consecuencias

- Concordia cambia el envío y la lectura de un mensaje, y dónde abre la conexión.
- Vettore cumple las dos. Su envío es un `POST` con un identificador del cliente, y no el `PUT` de «Reintentos».
- Ninguna herramienta lo comprueba.

## Descartado

- **Una regla propia para no guardar dos veces un mensaje:** es la de «Reintentos», y se escribiría dos veces.
- **Que la lectura se marque siempre hasta un mensaje, y no uno por uno:** lo hacen Matrix y XMPP
  ([XEP-0333](https://xmpp.org/extensions/xep-0333.html)), y conviene cuando el servidor guarda el historial. Con
  cifrado de extremo a extremo daría por leído un mensaje que el dispositivo no pudo abrir. Lo elige cada producto.
- **Dónde vive el historial, y si el mensaje va cifrado:** lo decide el producto.
