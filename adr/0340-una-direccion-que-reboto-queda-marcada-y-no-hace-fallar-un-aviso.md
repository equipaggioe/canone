# ADR-0340 · Una dirección que rebotó queda marcada y no hace fallar un aviso

- **Estado:** Aceptada. El 2026-12-27 el desarrollador pidió corregir que nada marcaba una dirección rebotada. Se eligió al construirlo *(propuesta)*: que la marca viva en Valkey, que la quite un correo entregado y que un aviso siga sin esa dirección.
- **Fecha:** 2026-12-27
- **Alcance:** «Correo y SMS» de [`plataformas/fastapi.md`](../plataformas/fastapi.md), «Cuentas» de [`plataformas/autenticacion.md`](../plataformas/autenticacion.md) y `plantilla/server/`

## Contexto

`fastapi.md` pedía marcar como inválida la dirección de un correo rebotado y decírselo al usuario. La plantilla solo guardaba `bounced` en el estado del mensaje, que dura un día y no dice de qué dirección era.

Equipaggio no manda más correos a una dirección que rebotó: responde 409 de tipo `email-suppressed`. Un aviso que no sale responde 503 y deshace el cambio, así que una cuenta con un correo rebotado no podía cambiar su contraseña, su teléfono ni ese mismo correo, porque el anterior también recibe el aviso.

## Decisión

1. El estado de un correo guarda también la marca de su dirección. El webhook `bounced` la escribe en Valkey, sin vencimiento, y un `delivered` a esa dirección la borra.
2. La clave de la marca lleva el SHA-256 de la dirección, no la dirección.
3. Un 409 de Equipaggio a un correo también la marca: el rebote pudo llegar pasado el día en que se guarda el estado.
4. Un aviso a una dirección que Equipaggio rechaza con ese 409 no hace fallar la petición, y sale a las demás. Un código a esa dirección responde 503, como cualquier mensaje que no sale.
5. `GET /api/account` responde `emailInvalid`, y la app lo dice en la pantalla de la cuenta.

## Consecuencias

- Los repositorios con cuentas copian los archivos de la plantilla, sin migración, vuelven a exportar su `openapi.json` y muestran `emailInvalid`.
- Si Valkey pierde la marca, el siguiente correo a esa dirección la vuelve a escribir.
- Una cuenta cuyo único contacto es un correo rebotado no recibe avisos por correo; el push sigue saliendo.

## Descartado

- **Una columna en `account`:** el rebote y el 409 llegan mientras otra transacción puede tener la fila tomada, pide una migración en cada repositorio, y la lista que decide si un correo sale es la de Equipaggio.
- **No intentar el correo si la dirección está marcada:** la marca seguiría puesta después de que alguien quite la dirección de la lista de Equipaggio.
