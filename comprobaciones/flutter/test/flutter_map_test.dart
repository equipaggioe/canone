// comprobaciones/flutter.md: lo que se comprobó de flutter_map.
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:latlong2/latlong.dart';

Widget mapa(MapController controlador, {List<Widget> capas = const []}) => MaterialApp(
      home: SizedBox(
        width: 800,
        height: 600,
        child: FlutterMap(
          mapController: controlador,
          options: const MapOptions(initialCenter: LatLng(0, 0), initialZoom: 5),
          children: capas,
        ),
      ),
    );

// Un HttpClient que falla como un servidor de teselas con un certificado que no se acepta.
class _SinTls implements HttpClient {
  @override
  Future<HttpClientRequest> openUrl(String method, Uri url) async =>
      throw const HandshakeException('prueba');

  @override
  dynamic noSuchMethod(Invocation invocation) => null;
}

void main() {
  testWidgets('la rueda del mouse hace zoom', (tester) async {
    final controlador = MapController();
    await tester.pumpWidget(mapa(controlador));
    final raton = TestPointer(1, PointerDeviceKind.mouse);
    await tester.sendEventToBinding(raton.hover(tester.getCenter(find.byType(FlutterMap))));
    await tester.sendEventToBinding(raton.scroll(const Offset(0, -100)));
    await tester.pumpAndSettle();
    expect(controlador.camera.zoom, greaterThan(5));
  });

  testWidgets('el mapa gana el arrastre a una capa con GestureDetector', (tester) async {
    final controlador = MapController();
    var arrastres = 0;
    await tester.pumpWidget(mapa(controlador, capas: [
      MarkerLayer(markers: [
        Marker(
          point: const LatLng(0, 0),
          width: 80,
          height: 80,
          child: GestureDetector(
            onPanUpdate: (_) => arrastres++,
            child: const ColoredBox(color: Colors.red),
          ),
        ),
      ]),
    ]));
    final centro = controlador.camera.center;
    await tester.drag(find.byType(ColoredBox).last, const Offset(100, 0));
    await tester.pumpAndSettle();
    expect(arrastres, 0);
    expect(controlador.camera.center, isNot(centro));
  });

  testWidgets('el fallo de una tesela no se propaga y se imprime sin contexto', (tester) async {
    final impresos = <String>[];
    final recibidos = <Object>[];
    final imprimir = debugPrint;
    debugPrint = (mensaje, {wrapWidth}) => impresos.add(mensaje ?? '');
    try {
      await HttpOverrides.runZoned(() async {
        await tester.pumpWidget(mapa(MapController(), capas: [
          TileLayer(
            urlTemplate: 'https://teselas.invalid/{z}/{x}/{y}.png',
            userAgentPackageName: 'comprobaciones',
            tileProvider: NetworkTileProvider(cachingProvider: const DisabledMapCachingProvider()),
            errorTileCallback: (tile, error, stackTrace) => recibidos.add(error),
          ),
        ]));
        await tester.runAsync(() => Future<void>.delayed(const Duration(seconds: 1)));
        await tester.pump();
      }, createHttpClient: (_) => _SinTls());
    } finally {
      debugPrint = imprimir;
    }
    expect(tester.takeException(), isNull);
    expect(recibidos, isNotEmpty);
    expect(recibidos, everyElement(isA<HandshakeException>()));
    expect(impresos, contains('HandshakeException: prueba'));
  });
}
