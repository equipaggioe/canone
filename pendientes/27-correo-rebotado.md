# Un correo que rebota

Tema pendiente: **sin decidir**. Salió de revisar `fastapi.md` contra posta el 2026-12-27.

## Estado (verificado 2026-12-27)

[fastapi.md](../plataformas/fastapi.md#correo-y-sms) pide que el servidor marque como inválida la dirección
de un correo rebotado y que la app se lo diga al usuario. La plantilla no lo hace:

- `services/deliveries.py` guarda `bounced` en el estado del mensaje, que dura un día en Valkey y no dice
  de qué dirección era. Nada lo lee para avisar al titular.
- Equipaggio no manda más correos a una dirección que rebotó: responde 409 de tipo `email-suppressed`
  (`services/email.py` de equipaggio).
- Un aviso que no sale responde 503 y deshace el cambio que contaba. Con el 409 pasaría lo mismo: esa
  cuenta no podría cambiar su contraseña, su teléfono ni ese correo, porque el anterior también recibe el
  aviso. Leído en el código y simulado con un 409; **sin confirmar** contra Equipaggio.

## Qué hay que decidir

1. Dónde vive la marca, y qué la quita.
2. Si un aviso sigue sin la dirección rebotada o hace fallar el cambio, como hoy.
3. Qué responde un código pedido a esa dirección: hoy, el mismo 503 que una falla de Equipaggio.
4. En qué respuesta lo lee la app, y dónde lo muestra.

## Una forma ya escrita

*(Propuesta)*: el commit `ffb333b` la construyó sin que se hubiera decidido, y se quitó. Se ve con
`git show ffb333b`, con sus pruebas:

| Pregunta | Qué hacía |
| :--- | :--- |
| 1 | Una clave en Valkey con el SHA-256 de la dirección, sin vencimiento. La escriben el webhook `bounced` y el 409, y la borra un correo entregado |
| 2 | El aviso sigue y sale a las demás direcciones |
| 3 | El mismo 503 |
| 4 | `emailInvalid` en `GET /api/account` |

Se descartó una columna en `account`: pide una migración en cada repositorio, y el 409 llega mientras otra
transacción puede tener la fila tomada.

posta conserva esa forma en su commit `e5247cd`, también sin decidir: la sección 7 de su
`docs/planes/canone.md`. Lo que se decida aquí decide la de posta.
