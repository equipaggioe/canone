# ADR-0333 · El dato vivo no pasa por un `load`

- **Estado:** Aceptada el 2026-12-26 por el desarrollador
- **Fecha:** 2026-12-26
- **Alcance:** «Carga de datos» de [`plataformas/sveltekit.md`](../plataformas/sveltekit.md#carga-de-datos)

## Contexto

`sveltekit.md` pedía todos los datos de la API en un `load`. En la web de vettore, los mensajes, los contactos
y los permisos llegan cifrados, viven descifrados en la pestaña y los cambia el WebSocket con cualquier pantalla
abierta. En la de concordia, la lista de conversaciones la usan dos pantallas a la vez, y cada mensaje que llega
cambia su contador. Las dos los guardan en una clase o un módulo de estado.

Un `load` corre al navegar o al invalidarlo, y la misma página prohíbe que escriba en un estado compartido.

## Decisión

1. El dato que cambia por el WebSocket, o que el navegador guarda o descifra, lo pide, lo guarda y lo actualiza
   su clase de «Estado».
2. Todo lo demás sigue en un `load`, también en esas webs: en vettore, las organizaciones, los dispositivos
   vinculados y el perfil.

## Consecuencias

- Una misma web tiene dos formas de pedir datos, y la que toca la decide el dato, no la pantalla.
- Ninguna herramienta lo comprueba.

## Descartado

- **Un ADR en vettore que se aparta de la regla:** concordia, y la próxima web con mensajes, lo repetirían.
- **Cargar en el `load` y copiar al estado:** el dato queda en dos copias, y `load` tendría un efecto secundario.
- **`invalidate` con cada mensaje del WebSocket:** vuelve a pedir por HTTP lo que el mensaje ya trajo, y el
  servidor de vettore suelta cada copia cuando el dispositivo la confirma: ya no tiene con qué responder.
