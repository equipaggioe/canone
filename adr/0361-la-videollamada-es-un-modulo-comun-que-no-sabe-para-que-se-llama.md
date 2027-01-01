# ADR-0361 · La videollamada es un módulo común que no sabe para qué se llama

- **Estado:** Aceptada. El usuario confirmó el 2026-12-31 los puntos 1 a 4. Se eligieron al construirlo *(propuesta)*:
  los puntos 5 a 7
- **Fecha:** 2026-12-31
- **Alcance:** «Videollamada» de `fastapi.md`, en el servidor que la adopta

## Contexto

La videollamada nació para que un operador compruebe quién es una persona, pero un producto también puede usarla para
ayudar a un cliente o atender un reclamo. Equipaggio ya junta a los dos lados sin saber para qué. El plan está en
[pendientes/33](../pendientes/33-videollamada-con-un-operador.md).

## Decisión

1. La llamada es un módulo aparte de la verificación. Cada producto declara sus motivos en `services/calling.py`: quién
   atiende, cuándo se puede llamar, qué se hace con la foto pedida y qué pasa al terminar. La verificación es uno.
2. Nadie llama si nadie atiende: el operador dice que atiende desde el panel.
3. El operador puede pedir una foto durante la llamada. En una verificación, reemplaza a la enviada, y es la única forma
   en que lo enviado cambia.
4. Cada producto decide si su verificación no usa la llamada, la ofrece o la exige para aprobar.
5. Atender vence a los 3 minutos si el panel no lo renueva: un operador que cerró la computadora no deja a nadie
   esperando.
6. Otro operador toma la llamada si el primero se fue y la persona sigue esperando.
7. Un webhook de Equipaggio que no es de un mensaje va a un manejador que `main.py` registra por su tipo. Así
   `routers/messages.py` se copia igual en un servidor sin llamadas.

## Consecuencias

- Un motivo nuevo es una entrada en `calling.py` y un valor en `CallReason`. El módulo no cambia.
- El servidor guarda quién llamó, quién atendió y cuándo, sin video ni sonido.
- Una decisión tomada sobre la foto anterior a la de la llamada responde 409: el operador ve primero la nueva.

## Descartado

- **Rutas de llamada dentro de la verificación:** cada motivo nuevo repetiría la espera, las llaves y los avisos.
- **Guardar en la base quién atiende:** seguiría atendiendo quien se fue sin decirlo.
- **Que el operador llame a la persona:** su teléfono tendría que sonar con la app cerrada. Se decide cuando un producto
  lo pida.
