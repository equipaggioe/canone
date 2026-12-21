# Correo entrante de los productos, del lado del producto

Tema pendiente: **decidido, sin construir**.

## Estado (verificado 2026-12-21)

«Mensajes» de [fastapi.md](../plataformas/fastapi.md) y la plantilla del servidor cubren solo lo
que el producto manda por Equipaggio:

- `services/transport.py`, donde el repositorio declara cómo sale un correo o un SMS;
- `services/webhooks.py` y `POST /api/webhooks/equipaggio`, que reciben los avisos de entrega;
- `/api/messages/{id}`, el estado de cada mensaje.

Ningún producto puede recibir correo.

percorso lo necesita: para confirmar o cancelar una cita, el SAT manda un token al correo de la
cita y da 5 minutos para escribirlo. Después manda la confirmación con el acuse en PDF. Equipaggio
recibe ese correo y se lo pasa al producto; su parte está en `docs/planes/correo_entrante.md` de
equipaggio.

## Qué se decidió

Decisiones del desarrollador, 2026-12-21:

| # | Decisión |
|---|---|
| 1 | Recibir correo, del lado del producto, va en la plantilla y en «Mensajes» de `fastapi.md`, junto a lo que ya hay de Equipaggio, y cada repositorio lo copia |
| 2 | El repositorio declara en una función qué hace con un correo recibido, como declara `email` y `sms` en `transport.py`. La plantilla verifica el webhook `email.received` y le pasa el mensaje |
| 3 | La plantilla trae las funciones para registrar y soltar una dirección en Equipaggio, con `equipaggio_key` |
| 4 | Al recibir el webhook, la plantilla baja de Equipaggio el mensaje completo (`message/rfc822`) y se lo pasa a la función del repositorio |

El contrato con Equipaggio: `PUT /email-addresses/{dirección}` idempotente, con `expiresAt`
opcional, y `DELETE` para soltarla; el webhook `email.received`, con
`data: {id, to, from, subject, receivedAt}`, en el sobre y con la firma de los avisos de hoy; y un
`GET` del mensaje completo.

## Cuándo se retoma

Cuando equipaggio tenga su parte, o antes, contra un Equipaggio simulado. Lo usa primero percorso.
