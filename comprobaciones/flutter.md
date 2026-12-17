# Comprobaciones de Flutter

Formato: [README.md](README.md).

| Qué se comprobó | Resultado | Versiones | Sistema | Fecha | Prueba |
| :--- | :--- | :--- | :--- | :--- | :--- |
| flutter_map hace zoom con la rueda del mouse | Sí en una prueba de widget: un `PointerScrollEvent` sobre el mapa sube el zoom de 5 a 5,5. En un navegador real, sin comprobar | flutter_map 8.3.2; Flutter 3.50.1 | Windows | 2026-12-16 | [flutter_map_test.dart](flutter/test/flutter_map_test.dart) |
| Una capa sobre flutter_map gana el arrastre con un `GestureDetector` | No: el mapa gana el gesto. El `onPanUpdate` de la capa no se llama y el mapa se mueve | flutter_map 8.3.2; Flutter 3.50.1 | Windows | 2026-12-16 | [flutter_map_test.dart](flutter/test/flutter_map_test.dart) |
| Un fallo de red de una tesela de flutter_map, como un `HandshakeException`, llega a la app | No se propaga: ningún `try`/`catch` ni la prueba lo reciben. flutter_map lo imprime con `debugPrint` como `HandshakeException: …`, sin nombrar la tesela ni flutter_map, y lo pasa a `errorTileCallback` | flutter_map 8.3.2; Flutter 3.50.1 | Windows | 2026-12-16 | [flutter_map_test.dart](flutter/test/flutter_map_test.dart) |
| `flutter build web` regenera `web_plugin_registrant.dart` al agregar un plugin, sin borrar `.dart_tool/flutter_build/` | Sí, en dos casos: al agregar `shared_preferences` y al agregar la plataforma web a un plugin por `path`. El registrant de `.dart_tool/flutter_build/` incluye el plugin | Flutter 3.50.1 | Windows | 2026-12-16 | [registrant.sh](flutter/registrant.sh) |
