# La videollamada entre una persona y un operador

Tema pendiente: **decidido y sin construir**. Una persona llama desde la app o la web de un producto, espera, y la
atiende un operador en el panel. Es la fase 3 de
[verificacion_de_identidad.md](../../equipaggio/docs/planes/verificacion_de_identidad.md) de Equipaggio, y **la
verificación de identidad es su primer motivo, no el único**: un producto puede usarla para ayudar a un cliente o para
atender un reclamo.

## Estado (verificado 2026-12-31)

| Pieza | Qué hay |
| :--- | :--- |
| Equipaggio | Las salas, sus llaves, la espera, las señales, los webhooks y coturn, en producción desde la 0.1.28. No sabe para qué es una llamada. Su [18_videollamada.md](../../equipaggio/docs/arquitectura/server/18_videollamada.md) dice el protocolo y lo que tiene que hacer el cliente |
| Servidor de la plantilla | La verificación con fotos ([pendientes/32](32-verificacion-de-identidad.md)). Una aprobación ya puede decir que se comprobó por videollamada, sin que exista la llamada. `POST /api/webhooks/equipaggio` responde 422 a un `video_room.*`, porque lo lee como un correo o un SMS |
| Web, panel y Flutter de la plantilla | La cámara de las fotos. Ninguna llamada |
| vettore | Una llamada completa en su web y en su app, con señales cifradas, timbre y dos cuentas en una sala. Sirve de base la reconexión; sus señales y su estado no, porque aquí se entra con la llave de la sala |

## Lo decidido

El usuario confirmó las reglas el 2026-12-31, y pidió que la llamada sirva también para otros motivos.

**De toda llamada**, en un módulo propio que no conoce la verificación:

| Regla | Por qué | Descartado |
| :--- | :--- | :--- |
| El operador activa «Estoy atendiendo». Sin nadie activo, la persona ve el horario y no puede llamar | Nadie espera en vano, aunque el operador llegue tarde | Un horario fijo; esperar siempre |
| Lleva sonido, y cada lado puede silenciarse | El operador guía a la persona | Solo video |
| Si la persona sale de la app, su video se detiene, y si vuelve sigue la misma llamada | Tiene que estar mirando | Seguir en segundo plano: pide un servicio en primer plano y permisos que Google revisa |
| El operador puede pedir una foto: el teléfono la toma con su cámara, a buena calidad, y la manda durante la llamada | Con datos móviles el video no alcanza para leer un documento ([medido](#la-calidad-del-video)) | Solo el video; guardar un cuadro de él |
| Se prueba en la web, el panel y la app mínimas de canone | No depende de ningún producto | Probarla directamente en un producto |

**Solo de la verificación**, en la suya:

| Regla | Por qué | Descartado |
| :--- | :--- | :--- |
| Cada producto declara en `verified.py` si no usa la llamada, la ofrece o la exige para aprobar | Un repartidor y un pasajero no piden lo mismo | Ofrecerla o exigirla siempre |
| La persona llama con sus fotos ya enviadas | El operador necesita las fotos para comparar | En cualquier momento; solo si el operador la pide |
| La foto que pide el operador entra en las de esa verificación | Queda con las demás, con su plazo de borrado | — |

## Cómo se separa *(propuesta)*

```text
llamada (común)                          motivo (de cada producto)
  sala, espera, atender, colgar    ◀───  verificación: con fotos enviadas, atiende quien tiene `verify`
  avisos, «Estoy atendiendo»       ◀───  soporte, reclamo…: sus propias reglas
  cámara, sonido, pedir foto       ───▶  qué se hace con la foto y al terminar
```

El repositorio declara sus motivos en `services/calling.py`, como declara sus documentos en `verified.py`. De cada uno
dice:

| Dato | En la verificación | En un ejemplo de soporte |
| :--- | :--- | :--- |
| Cuándo puede llamar la persona | Con una verificación enviada | Siempre |
| Qué permiso atiende | `verify` | Uno propio |
| Qué ve el operador junto al video | Las fotos y los datos | Lo que ponga el producto |
| Qué se hace con la foto pedida | Se agrega a la verificación | Se guarda con la llamada, o no se ofrece |
| Qué pasa al terminar | El operador decide | Nada |

| Paso | Ruta del servidor del producto | Qué hace con Equipaggio |
| :--- | :--- | :--- |
| La persona pregunta si puede llamar | `GET /api/calls/availability` | Nada |
| La persona llama | `PUT /api/calls/{id}`, con el motivo y su objeto, como una verificación | Crea la sala. Repetida, da la misma |
| Cada lado entra, o vuelve a entrar | `POST /api/calls/{id}/key` | Pide la llave de su lado, y la devuelve con la dirección del WebSocket |
| Equipaggio avisa quién está | `POST /api/webhooks/equipaggio`, con `video_room.*` | Guarda el estado, y con `waiting` avisa a los operadores de ese motivo |
| Cualquiera cuelga | `POST /api/calls/{id}/end` | Termina la sala |

- El servidor guarda de cada llamada su motivo, quién la inició, quién atendió, cuándo empezó y cuándo terminó. No guarda
  video ni sonido.
- El primer operador que atiende la toma; el segundo recibe 409.
- El navegador y la app se conectan directo a Equipaggio con su llave, y nunca ven la clave del producto.

## La calidad del video

El 2026-12-31, lo que mandó un Galaxy S10e con Chrome 159 a una computadora en otra red o en la misma, con el tope de
500 kbps y la cámara a 480 × 640 y 15 cuadros:

| Red del teléfono | Camino | Lo que el navegador calcula que puede mandar | Lo que mandó |
| :--- | :--- | :--- | :--- |
| Wi‑Fi | Directo | Unos 1000 kbps | 500 kbps, tamaño completo |
| Wi‑Fi | Por coturn | Unos 1100 kbps | 500 kbps, tamaño completo |
| Datos móviles | Directo | De 114 a 219 kbps, y 419 al empezar | De 54 a 173 kbps, con un tramo a 360 × 480 |
| Datos móviles | Por coturn | De 267 a 419 kbps | De 141 a 313 kbps, tamaño completo |

**Limita la red móvil**, y no la cámara, el codificador ni coturn: el navegador dice `bandwidth`, casi sin paquetes
perdidos. Con una llamada por camino no se sabe si coturn ayuda o si la red cambió entre las dos. El tope de 500 kbps se
queda: con Wi‑Fi se usa entero, y sin señal no estorba.

## Pasos *(propuesta)*

| # | Qué | Termina cuando |
| :--- | :--- | :--- |
| 1 | **Hecho:** por qué el teléfono manda tan poco | [La calidad del video](#la-calidad-del-video) |
| 2 | El servidor: el módulo de la llamada, los webhooks `video_room.*`, «Estoy atendiendo», los avisos, y la verificación como primer motivo | Pasan sus pruebas con un Equipaggio falso, también con un segundo motivo de ejemplo |
| 3 | La lógica de la llamada en la web: señales, reconexión, cámara, micrófono, la foto y el tope de 500 kbps | Dos navegadores hablan con un Equipaggio real, y vuelven después de cortar la red |
| 4 | Las pantallas: la espera y la llamada de la persona; la cola y la llamada del operador, junto a las fotos | `verification.sh` hace una verificación entera con llamada |
| 5 | La lógica y las pantallas en Flutter, con flutter_webrtc | Una llamada entre la app, en el S10e con datos móviles, y el panel |
| 6 | Escribir la videollamada en `fastapi.md`, `sveltekit.md` y `flutter.md`, los ADR, y qué copia cada repositorio | `verificar.py --canone` pasa |

## Lo que cambia en un producto que la adopta

- `connect-src wss://equipaggio.net` en la CSP de su web y de su panel, y `camera` y `microphone` en `permissions`.
- Su app de Flutter crece unos 12 MB en un teléfono de 64 bits: es lo que ocupa la biblioteca de WebRTC en la de
  vettore. En iPhone no se midió.
- Su aviso de privacidad nombra a Equipaggio, que conecta la llamada y no la graba.

## Fuera de esta fase

- **Que el operador llame a la persona.** Aquí siempre llama la persona. Al revés hace falta que su teléfono suene con la
  app cerrada, con un aviso de llamada entrante en Android y en iPhone. El módulo no lo impide, y se decide cuando un
  producto lo pida.

## Sin verificar

- La llamada en Safari de iPhone, y entre un navegador y flutter_webrtc.
- Si la foto pedida durante la llamada sale a tamaño completo sin cortar el video, en Android y en iPhone: la cámara ya
  está abierta a la resolución de la llamada.
- Cuánta transferencia incluye el VPS de Equipaggio, que limita las llamadas que pasan por coturn.
