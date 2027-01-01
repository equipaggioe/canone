# La videollamada para verificar la identidad de una persona

Tema pendiente: **sin construir; las decisiones de abajo son propuestas**. Es la fase 3 de
[verificacion_de_identidad.md](../../equipaggio/docs/planes/verificacion_de_identidad.md) de Equipaggio. Agrega a la
verificación con fotos ([pendientes/32](32-verificacion-de-identidad.md)) una llamada entre la persona y quien decide.

## Estado (verificado 2026-12-31)

| Pieza | Qué hay |
| :--- | :--- |
| Equipaggio | Las salas, sus llaves, la espera, las señales, los webhooks y coturn, en producción desde la 0.1.28. Su [18_videollamada.md](../../equipaggio/docs/arquitectura/server/18_videollamada.md) dice el protocolo y lo que tiene que hacer el cliente |
| Servidor de la plantilla | La verificación con fotos. Una aprobación ya puede decir que se comprobó por videollamada, sin que exista la llamada. `POST /api/webhooks/equipaggio` responde 422 a un `video_room.*`, porque lo lee como un correo o un SMS |
| Web, panel y Flutter de la plantilla | La cámara de las fotos. Ninguna llamada |
| vettore | Una llamada completa en su web y en su app, con señales cifradas, timbre y dos cuentas en una sala. Sirve de base la reconexión; sus señales y su estado no, porque aquí se entra con la llave de la sala |

## Cómo funciona *(propuesta)*

```text
persona: manda sus fotos ─▶ «Iniciar videollamada» ─▶ espera ─▶ habla y muestra su documento ─▶ recibe el resultado
operador: aviso ─▶ cola ─▶ «Atender» ─▶ ve el video junto a las fotos ─▶ decide ─▶ la llamada termina
```

| Paso | Ruta del servidor del producto | Qué hace con Equipaggio |
| :--- | :--- | :--- |
| La persona la inicia | `PUT /api/verifications/{id}/calls/{callId}` | Crea la sala. Repetida, da la misma |
| La persona o el operador entran, o vuelven a entrar | `POST /api/verifications/{id}/calls/{callId}/key` | Pide la llave de su lado y la devuelve con la dirección del WebSocket |
| Equipaggio avisa quién está | `POST /api/webhooks/equipaggio`, con `video_room.*` | Guarda el estado, y con `waiting` avisa a los operadores |
| El operador decide o cuelga, o la persona cancela | `PUT …/decision` o `POST …/calls/{callId}/end` | Termina la sala |

- El servidor del producto guarda cada llamada en una tabla: quién la inició, quién atendió, cuándo empezó y terminó.
  No guarda video ni sonido.
- El primer operador que toca «Atender» la toma; el segundo recibe 409.
- El navegador y la app se conectan directo a Equipaggio con su llave, y nunca ven la clave del producto.

## Decisiones por confirmar

| # | Qué | Opciones | Recomendada, y por qué |
| :--- | :--- | :--- | :--- |
| 1 | Si la llamada es obligatoria | A. Cada producto lo declara en `verified.py`: no la usa, la ofrece o la exige para aprobar. B. Siempre se ofrece. C. Siempre se exige | **A.** Un repartidor y un pasajero no piden lo mismo, y `verified.py` ya lleva lo propio de cada producto |
| 2 | Cuándo puede empezarla la persona | A. Con sus fotos ya enviadas. B. En cualquier momento. C. Solo si el operador la pide | **A.** El operador necesita las fotos para comparar, y no atiende a quien todavía no manda nada |
| 3 | Cómo sabe la persona si hay alguien | A. El operador activa «Estoy atendiendo» en el panel, y sin nadie activo la persona ve el horario y no puede llamar. B. Un horario fijo en la configuración. C. Siempre puede esperar | **A.** Un horario dice que hay alguien aunque no haya llegado. Con el interruptor, nadie espera en vano |
| 4 | Cómo leer el documento si el video se ve mal | A. Durante la llamada, el operador toca «Pedir foto»: el teléfono de la persona toma una foto con su cámara, a buena calidad, y la manda como las demás. B. Solo el video. C. Guardar un cuadro del video | **A.** En la primera llamada real el video del teléfono bajó a 240 × 320, y ahí no se lee un documento. Un cuadro de ese video se vería igual de mal |
| 5 | Si el sonido es parte de la llamada | A. Con sonido, y cada lado puede silenciarse. B. Solo video | **A.** El operador le pide a la persona que gire la cara o mueva el documento |
| 6 | Qué pasa si la persona sale de la app durante la llamada | A. El video se detiene y el sonido sigue un momento; si vuelve, sigue la misma sala. B. La llamada sigue en segundo plano, con un aviso fijo de Android | **A.** Aquí la persona tiene que estar mirando. B pide un servicio en primer plano y sus permisos, que Google revisa |
| 7 | Dónde se prueba | A. En la web, el panel y la app mínimas de canone, contra un Equipaggio en la máquina de pruebas, y después contra el VPS. B. Directamente en un producto | **A.** Así se hizo con las fotos, y no depende de ningún producto |

La 4 cambia algo de lo ya construido: una foto pedida en la llamada entra en una verificación ya enviada, y hoy lo
enviado no cambia.

## Pasos *(propuesta)*

| # | Qué | Termina cuando |
| :--- | :--- | :--- |
| 1 | Averiguar por qué el teléfono mandó el video a 80 kbps y 240 × 320 | Se sabe si es la red, la cámara o el codificador, y se corrige o se escribe el límite |
| 2 | El servidor: la tabla, las rutas, los webhooks `video_room.*` y los avisos a los operadores | Pasan sus pruebas con un Equipaggio falso |
| 3 | La lógica de la llamada en la web: señales, reconexión, cámara, micrófono y el tope de 500 kbps | Dos navegadores hablan con un Equipaggio real, y vuelven después de cortar la red |
| 4 | Las pantallas: la espera y la llamada de la persona, y la cola y la llamada junto a las fotos del operador | `verification.sh` hace una verificación entera con llamada |
| 5 | La lógica y las pantallas en Flutter, con flutter_webrtc | Una llamada entre la app, en el S10e con datos móviles, y el panel |
| 6 | Escribir «Videollamada» en `fastapi.md`, `sveltekit.md` y `flutter.md`, los ADR, y qué copia cada repositorio | `verificar.py --canone` pasa |

## Lo que cambia en un producto que la adopta

- `connect-src wss://equipaggio.net` en la CSP de su web y de su panel, y `camera` y `microphone` en `permissions`.
- Su app de Flutter crece unos 12 MB en un teléfono de 64 bits: es lo que ocupa la biblioteca de WebRTC en la de
  vettore. En iPhone no se midió.
- Su aviso de privacidad nombra a Equipaggio, que conecta la llamada y no la graba.

## Sin verificar

- La llamada en Safari de iPhone, y entre un navegador y flutter_webrtc.
- Si la foto pedida durante la llamada sale a tamaño completo sin cortar el video, en Android y en iPhone: la cámara ya
  está abierta a la resolución de la llamada.
- Cuánta transferencia incluye el VPS de Equipaggio, que limita las llamadas que pasan por coturn.
