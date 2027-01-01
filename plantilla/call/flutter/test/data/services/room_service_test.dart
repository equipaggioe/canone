import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/data/services/room_service.dart';

void main() {
  late HttpServer server;
  late String url;

  setUp(() async {
    server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    url = 'ws://127.0.0.1:${server.port}';
  });

  tearDown(() => server.close(force: true));

  test('the room is entered with the key in the subprotocol, and says why it closes', () async {
    String? offered;
    server
        .transform(
          WebSocketTransformer(
            protocolSelector: (protocols) {
              offered = protocols.join(', ');
              return protocols.first;
            },
          ),
        )
        .listen((socket) {
          socket
            ..add('hello')
            ..listen((message) => socket.close(4001, message as String));
        });
    final link = await const RemoteRoomService().enter(VideoCallEntry(url: url, key: 'the-key'));
    link.send('bye');
    expect(await link.messages.toList(), ['hello']);
    expect((offered, link.closeCode), ('video-room, the-key', 4001));
  });

  test('a room out of reach throws what the screen waits for', () async {
    await server.close();
    await expectLater(
      const RemoteRoomService().enter(VideoCallEntry(url: url, key: 'the-key')),
      throwsA(isA<IOException>()),
    );
  });
}
