# Un servidor pide credenciales de lo que su producto no usa

Tema pendiente: **visto en percorso, sin decidir**.

## Estado (verificado 2026-12-09)

`config.py` de [plantilla/server/](../plantilla/server/) exige todos sus campos de `Settings`, sean cuales sean `METHODS`, `PUSH` y `CLIENTS` del repositorio. Percorso entra con passkey y código por SMS, no envía push y no tiene apps; aun así, su instalación tiene que dar cinco credenciales que no usa:

| Credencial | De qué es | Valor sin usarla |
| :--- | :--- | :--- |
| `app_origins` | Passkeys de apps de Android | `[]` |
| `firebase_credentials` | Push por FCM | `{}` |
| `review_codes` | Teléfonos de revisión de una tienda | `{}` |
| `sms_hashes` | SMS que completa una app de Android | `{}` |
| `vapid_key` | Web Push | Una clave válida: `services/web_push.py` deriva la clave privada al importarse, aunque `PUSH` no tenga Web Push |

[fastapi.md](../plataformas/fastapi.md#push) y [autenticacion.md](../plataformas/autenticacion.md#código-por-sms) ya dicen `{}` para un despliegue sin FCM o sin teléfonos de revisión, pero no dicen que el campo se pueda omitir. Los archivos de la plantilla se copian sin editar, así que el cambio va en Canone.

## Qué hay que decidir

1. Si un campo de lo que el producto no usa se vuelve opcional en `config.py`, con su valor vacío por defecto, o si `Settings` se arma según `METHODS`, `PUSH` y `CLIENTS`.
2. Si `vapid_key` se lee solo al enviar por Web Push, para que un producto sin él no la necesite.
3. Si quien instala deja de pasarle a `credentials.py` las credenciales de lo que el producto no usa.
