import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/domain/models/room_signal.dart';

void main() {
  test('what the room sends is read', () {
    expect(
      RoomSignal.parse(
        '{"type": "ready", "data": {"side": "guest", "peer": true, "relayOnly": false, '
        '"expiresAt": "2026-12-31T20:00:00Z", "iceServers": [{"urls": ["turn:a"], "username": "u"}]}}',
      ),
      isA<RoomReady>()
          .having((ready) => ready.hasPeer, 'hasPeer', isTrue)
          .having((ready) => ready.isRelayOnly, 'isRelayOnly', isFalse)
          .having((ready) => ready.servers.single['username'], 'username', 'u'),
    );
    expect(RoomSignal.parse('{"type": "peer_left"}'), isA<PeerLeft>());
    expect(
      RoomSignal.parse(
        '{"type": "candidate", "data": {"candidate": "c", "sdpMid": null, "sdpMLineIndex": 1}}',
      ),
      isA<PathReceived>().having((signal) => signal.path.line, 'line', 1),
    );
    expect(RoomSignal.parse('{"type": "error", "data": {"status": 422}}'), isNull);
  });

  test('a path says each member that the room asks for', () {
    expect(jsonDecode(RoomMessage.path(const NetworkPath('c', mid: '0', line: 0))), {
      'type': 'candidate',
      'data': {'candidate': 'c', 'sdpMid': '0', 'sdpMLineIndex': 0, 'usernameFragment': null},
    });
  });
}
