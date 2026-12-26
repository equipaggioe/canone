# ADR-0332 · El stack de Flutter suma geolocator, flutter_local_notifications, timezone y barcode_widget

- **Estado:** Aceptada el 2026-12-24 por el desarrollador
- **Fecha:** 2026-12-24
- **Alcance:** el bloque de Flutter de [`stack.md`](../stack.md#flutter)
- **Reemplaza en parte:** el punto 1 del [ADR-0259](0259-el-stack-de-flutter-suma-geolocator-clock-fake-async-y-flutter-launcher-icons.md),
  en lo que dice de geolocator

## Contexto

La app de usuario de cadenza lee la posición con la app en segundo plano, hace sonar una alarma a una hora
sin conexión, muestra la hora de una garita que está en otra zona horaria y dibuja un código QR. El stack
no tenía nada para eso: firebase_messaging necesita señal y al servidor en ese momento, flutter_timezone
solo dice la zona del dispositivo, y mobile_scanner solo lee códigos.

## Decisión

El bloque de Flutter suma:

1. **geolocator 14.2.0**, para la posición. Trae el servicio en primer plano de Android, la precisión y si
   la posición es falsa.
2. **flutter_local_notifications 23.2.0**, para un aviso o una alarma que el dispositivo muestra a una hora.
3. **timezone 0.11.2**, para mostrar una hora en una zona que no es la del dispositivo. El anterior la pide
   además para programar un aviso.
4. **barcode_widget 2.0.5**, para dibujar un código QR o de barras en la pantalla.

## Consecuencias

- banditore, consegne y vettore declaran geolocator; consegne, flutter_local_notifications, y vettore,
  qr_flutter. `verificar.py` les pide estas versiones, y vettore cambia de paquete para el QR.
- Los canales de los avisos que llegan por FCM los sigue creando la `Application`
  ([ADR-0183](0183-windows-va-sin-firmar-y-los-canales-de-flutter-los-crea-su-application.md)).
- Cómo sigue la posición con el teléfono en reposo queda en
  [pendientes/18-posicion-en-segundo-plano.md](../pendientes/18-posicion-en-segundo-plano.md).

## Descartado

- **location:** por defecto pide el permiso de ubicación «todo el tiempo» para seguir en segundo plano.
- **flutter_background_geolocation:** pide una licencia de pago para compilar en Release.
- **alarm:** suena como despertador, y no muestra los avisos comunes: harían falta los dos paquetes.
- **awesome_notifications:** hace lo mismo que flutter_local_notifications, con muchas menos descargas.
- **time_machine2:** cubre las zonas horarias, y flutter_local_notifications pediría timezone igual.
- **qr_flutter:** su última versión es de mayo de 2023. barcode_widget es del autor de pdf, que ya está en
  el stack.
