# ADR-0268 · Un correo o un SMS sale dentro de la petición, y el webhook de Equipaggio dice cómo terminó

- **Estado:** Aceptada el 2026-12-04 por el desarrollador: los envíos que fallan sin que nadie se
  entere violan «Sin fallbacks» de [principios.md](../principios.md#sin-fallbacks). Pidió también
  que el webhook diga si el SMS llegó y que un aviso que no sale cancele el cambio. Los puntos
  marcados *(propuesta)* se eligieron al construirlo, sin preguntar.
- **Fecha:** 2026-12-04
- **Alcance:** «Correo y SMS», «Envíos al exterior» y «Cumplimiento» de
  [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Cumplimiento» de
  [`plataformas/autenticacion.md`](../plataformas/autenticacion.md); de `plantilla/server/`,
  `services/deliveries.py`, `webhooks.py`, `transport.py`, `codes.py`, `notices.py` y los
  `send_code`, `routers/messages.py` y las rutas de los códigos, `schemas/messages.py`,
  `MessageStatus`, `equipaggio_webhook_key` y sus pruebas; las credenciales de prueba de
  `plantilla/.github/workflows/ci.yml`, `.github/workflows/infra.yml` y `scripts/infra/deploy.sh`

## Contexto

`services/messages.py` mandaba todo correo y SMS después del commit, y un envío que fallaba iba al
log sin cambiar la respuesta. Con un código, eso deja a la persona esperando un SMS que nunca
sale: en banditore, con las credenciales sin cargar en el VPS, la app respondía «código enviado»
y Equipaggio no recibía nada. Equipaggio, además, solo confirma que el SMS entró en su cola; si
después falla, por ejemplo sin un teléfono de la pasarela conectado, lo dice minutos más tarde por
su webhook, que la plantilla no recibía.

## Decisión

1. Un correo o un SMS, de un código o de un aviso, sale dentro de la petición con
   `services/deliveries.py`, antes de responder. El push sigue saliendo después del commit con
   `services/messages.py`: le llega a otra persona.
2. Si Equipaggio no acepta el mensaje o no responde (`httpx.HTTPError`), la petición responde 503
   de tipo `message-not-sent` *(propuesta)*, se deshace con el cambio que el aviso contaba, y el
   log guarda la causa.
3. `transport.email` y `transport.sms` reciben el id del mensaje, el del `PUT` a Equipaggio.
4. El estado de cada mensaje se guarda en Valkey por un día *(propuesta)*, por su id: `queued`,
   `review` para el teléfono de revisión, y lo que diga el webhook. Un `sent` tardío no deshace
   el final.
5. La petición de un código responde 202 con `MessageView` y `Location` en
   `/api/messages/{id}`, que cualquiera lee con el id *(propuesta: el id es un uuid aleatorio)*.
6. El webhook llega a `POST /api/webhooks/equipaggio`, firmado con Ed25519 (`v1a`) y verificado
   con `equipaggio_webhook_key`, un campo obligatorio de `Settings`. Un `webhook-id` repetido
   responde 204 sin efecto, guardado 4 días; uno con otra llave, otro cuerpo o una hora a más de
   5 minutos, 401.

## Consecuencias

- La persona sabe en el momento si su código no salió, y después si no llegó; el operador ve la
  causa en el log.
- Un repositorio que actualiza la plantilla necesita `equipaggio_webhook_key` antes de desplegar:
  sin ella el servidor no arranca. La saca de las llaves del webhook de su cliente en Equipaggio,
  donde también pone la dirección del webhook.
- Los clientes leen 202 y el id del mensaje en las rutas de los códigos, en lugar de 204.
- Un código sale aunque el commit de su petición falle después: vive en Valkey y sigue valiendo.
- Un push que falla sigue yendo solo al log: falta decidir qué canal avisa al operador.

## Descartado

- **Seguir mandando después del commit:** la respuesta ya se confirmó, y un fallo no puede llegar
  a la persona.
- **Reintentar en segundo plano:** la persona no sabe si esperar, y un SMS que sale tarde llega
  con el código vencido.
- **Que el cliente consulte el estado por teléfono:** cualquiera sabría a qué números se mandó un
  código.
- **Guardar el estado en la base:** dura lo que el código, como los códigos, que viven en Valkey.
