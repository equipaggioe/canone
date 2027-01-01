# La videollamada entre una persona y un operador

Tema pendiente: **están construidos el servidor, la web y el panel; falta Flutter**. Una persona llama desde la app o la web de un producto, espera, y la
atiende un operador en el panel. Es la fase 3 de
[verificacion_de_identidad.md](../../equipaggio/docs/planes/verificacion_de_identidad.md) de Equipaggio, y **la
verificación de identidad es su primer motivo, no el único**: un producto puede usarla para ayudar a un cliente o para
atender un reclamo.

## Estado (verificado 2026-12-31)

| Pieza | Qué hay |
| :--- | :--- |
| Equipaggio | Las salas, sus llaves, la espera, las señales, los webhooks y coturn, en producción desde la 0.1.28. No sabe para qué es una llamada. Su [18_videollamada.md](../../equipaggio/docs/arquitectura/server/18_videollamada.md) dice el protocolo y lo que tiene que hacer el cliente |
| Servidor de la plantilla | La verificación con fotos ([pendientes/32](32-verificacion-de-identidad.md)) y [la llamada](#el-servidor), probada también contra el Equipaggio publicado |
| Web y panel de la plantilla | La cámara de las fotos, y [la llamada](#la-llamada-en-la-web) con [sus pantallas](#las-pantallas) |
| Flutter de la plantilla | La cámara de las fotos. Ninguna llamada |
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

## El servidor

Está en `plantilla/server/`, con el
[ADR-0361](../adr/0361-la-videollamada-es-un-modulo-comun-que-no-sabe-para-que-se-llama.md) y «Videollamada» de
[fastapi.md](../plataformas/fastapi.md#videollamada), que dice cómo es. Ningún repositorio lo copió.

```text
llamada (común)                          motivo (de cada producto, en calling.py)
  sala, espera, atender, colgar    ◀───  verificación: con fotos enviadas, atiende quien tiene `verify`
  avisos, quién atiende            ◀───  soporte, reclamo…: sus propias reglas
  pedir una foto                   ───▶  qué se hace con la foto y al terminar
```

El navegador y la app se conectan directo a Equipaggio con su llave, y nunca ven la clave del producto.

## La llamada en la web

Es la clase `VideoCall`, en `plantilla/call/both/`, la misma para la persona y el operador: «Videollamada» de
[sveltekit.md](../plataformas/sveltekit.md#videollamada). El 2026-12-31, dos Chromium 1254 hablaron con ella contra el
Equipaggio publicado, la persona en una red aparte:

| Qué se probó | Resultado |
| :--- | :--- |
| Verse, entrar el segundo | 2,1 s, directo |
| Cortar la red de la persona 8 s y 20 s | Volvieron 3,2 y 3,1 s después de volver la red |
| Recargar la página, con la red dejando pasar por UDP solo a coturn | Volvieron en 2,5 s, por coturn |
| Soltar la cámara y abrirla otra vez | El video se detuvo y volvió, en la misma llamada |
| Terminar la sala desde el servidor | Los dos lados terminaron |

## Las pantallas

Están en `plantilla/call/web/` y `panel/`, y «Videollamada» de
[sveltekit.md](../plataformas/sveltekit.md#videollamada) dice cómo son. `verification.sh` hace con ellas una
verificación entera: la persona encuentra que nadie atiende, el operador empieza a atender, hablan, llega la foto pedida
de 1620 × 1080, cada lado recarga su página y vuelve, y el operador aprueba y cuelga. En CI las salas son las de
`scripts/infra/verification/rooms.py`.

El 2026-12-31, la misma prueba pasó contra el Equipaggio publicado, con el servidor de la plantilla. Lo único que no fue
igual que en producción son los webhooks: no llegan a la máquina de la prueba, y un programa los armó con lo que respondía
`GET /video-rooms/{id}`.

Se eligieron al construirlas *(propuesta)*:

- El operador ve lo que va a revisar antes de atender, y atiende con un segundo clic.
- El operador ve la cámara de la foto mientras la persona la apunta.
- La foto que llega en la llamada se abre sola.
- Decidir no cuelga: el operador se despide y cuelga.
- Recargar el panel deja de atender.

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
| 2 | **Hecho:** el servidor: el módulo de la llamada, los webhooks `video_room.*`, quién atiende, los avisos, y la verificación como primer motivo | Pasan sus pruebas con un Equipaggio falso, también con un motivo que no es la verificación |
| 3 | **Hecho** ([resultados](#la-llamada-en-la-web)): la lógica de la llamada en la web: señales, reconexión, cámara, micrófono, la foto y el tope de 500 kbps | Dos navegadores hablan con un Equipaggio real, y vuelven después de cortar la red |
| 4 | **Hecho** ([resultados](#las-pantallas)): las pantallas: la espera y la llamada de la persona; la cola y la llamada del operador, junto a las fotos | `verification.sh` hace una verificación entera con llamada |
| 5 | La lógica y las pantallas en Flutter, con flutter_webrtc | Una llamada entre la app, en el S10e con datos móviles, y el panel |
| 6 | Escribir la videollamada en `sveltekit.md` y `flutter.md`, los ADR, y qué copia cada repositorio | `verificar.py --canone` pasa |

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

- La llamada de la web en un teléfono: se probó en Chromium de Linux, con una cámara simulada.
- La llamada en Safari de iPhone, y entre un navegador y flutter_webrtc.
- Si la foto pedida durante la llamada sale a tamaño completo sin cortar el video, en Android y en iPhone: la cámara ya
  está abierta a la resolución de la llamada.
- Cuánta transferencia incluye el VPS de Equipaggio, que limita las llamadas que pasan por coturn.
