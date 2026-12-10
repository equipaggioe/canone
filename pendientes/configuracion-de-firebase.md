# La configuración de Firebase en las apps de Flutter

Tema pendiente: **decidido en banditore, sin correr y sin regla en canone**.

## Estado (verificado 2026-12-10)

[flutter.md](../plataformas/flutter.md) dice cómo se piden y se reciben los push, pero no cómo se
configura Firebase en la app. La guía oficial pide correr `flutterfire configure`, que genera
`lib/firebase_options.dart`, e iniciar con `Firebase.initializeApp(options:
DefaultFirebaseOptions.currentPlatform)`. Se vuelve a correr al agregar una plataforma o un
producto de Firebase. El archivo lleva identificadores que la guía llama no secretos. El plugin
de Gradle solo hace falta para Crashlytics y Performance Monitoring.

banditore decidió en su ADR-0040, punto 6, el archivo que genera `flutterfire configure`, sin
`google-services.json`. Hoy sus dos apps arrancan con un `firebase_options.dart` escrito a mano.
Correrlo pide Firebase CLI, FlutterFire CLI y entrar con la cuenta de Firebase del producto.

## Qué falta

1. Correr `flutterfire configure` en `mobile-customer/` y `mobile-vendor/` de banditore.
2. Escribir la regla en `flutter.md`, con su fuente en `fuentes/`.
