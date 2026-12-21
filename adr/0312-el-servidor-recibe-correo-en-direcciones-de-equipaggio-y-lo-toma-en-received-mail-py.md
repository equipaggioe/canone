# ADR-0312 · El servidor recibe correo en direcciones de Equipaggio y lo toma en `received_mail.py`

- **Estado:** Aceptada el 2026-12-21 por el desarrollador, en el pendiente del correo entrante de
  los productos: recibir correo va en la plantilla, junto a lo que ya hay de Equipaggio; el
  repositorio declara qué hace con un correo recibido, como declara cómo sale uno; la plantilla
  registra y suelta las direcciones, y baja el mensaje antes de pasárselo. Los puntos marcados
  *(propuesta)* se eligieron al construirlo.
- **Fecha:** 2026-12-21
- **Alcance:** [`fastapi.md`](../plataformas/fastapi.md), «Correo y SMS»; `services/transport.py`,
  `services/received_mail.py`, `routers/messages.py` y `schemas/messages.py` de la plantilla del servidor,
  y [`scripts/verificar.py`](../scripts/verificar.py)

## Contexto

percorso agenda citas en el sitio del SAT, que manda un token al correo de la cita y da 5 minutos
para escribirlo. Equipaggio recibe ese correo en direcciones que cada producto registra, y le avisa
con el webhook `email.received` (ADR-0037 de equipaggio). La plantilla ya habla con Equipaggio:
`transport.py` pone los mensajes en su API, y `routers/messages.py` recibe sus webhooks.

## Decisión

1. Recibir correo, del lado del producto, va en la plantilla y en «Correo y SMS» de `fastapi.md`,
   y cada repositorio lo copia.
2. `transport.py` trae `register_address`, `release_address` y `received_email`, que llaman a
   `PUT` y `DELETE` de `/email-addresses/{dirección}` y a `GET /email-received/{id}` de
   Equipaggio, con `equipaggio_key`.
3. El webhook de `routers/messages.py` lee el tipo, y un `email.received` baja el mensaje completo
   y se lo pasa a `received` de `services/received_mail.py`, que declara el repositorio, como `transport.py`.
4. *(propuesta)* Si bajar el mensaje o `received` fallan, el webhook no responde 2xx ni guarda su
   `webhook-id`, y Equipaggio lo reintenta.
5. *(propuesta)* `received_mail.py` es de los archivos que el repositorio completa, y el de la plantilla no
   hace nada: la plantilla no registra direcciones. Nombra el tipo del correo solo para el
   chequeo de tipos, porque `schemas/messages.py` es de un servidor con cuentas.

## Consecuencias

- Un servidor recibe correo sin servidor de correo propio, con la clave y la firma de webhook que
  ya usa para enviar.
- Cambian `routers/messages.py` y `schemas/messages.py`, que se copian sin editar: cada servidor
  con cuentas los vuelve a copiar.
- El repositorio filtra por remitente en `received`: cualquiera puede escribir a una dirección.

## Descartado

- **Que cada repositorio escriba su lado:** repite en cada uno la firma, el reintento y la bajada
  del mensaje, que ya están en la plantilla para los demás webhooks.
- **Que `received` reciba solo el id y baje el mensaje él mismo:** la autenticación y los errores
  quedarían en cada repositorio.
- **Llamarlo `inbox.py`:** banditore ya tiene un `services/inbox.py`, el de sus avisos.
