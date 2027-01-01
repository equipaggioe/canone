import 'dart:io';

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/data/services/rtc_service.dart';
import 'package:PIEZA/domain/models/room_signal.dart';
import 'package:PIEZA/ui/call/video_call_controller.dart';

import '../../call_fakes.dart';

const _offer = '{"type": "description", "data": {"type": "offer", "sdp": "an offer"}}';
const _answer = '{"type": "description", "data": {"type": "answer", "sdp": "an answer"}}';
const _servers = '{"type": "ice_servers", "data": {"iceServers": [{"urls": ["turn:new"]}]}}';
const _asksForServers = '{"type":"ice_servers"}';

String _path(String candidate) =>
    '{"type": "candidate", "data": {"candidate": "$candidate", "sdpMid": "0", "sdpMLineIndex": 0}}';

void main() {
  late FakeRtcService rtc;
  late FakeRoomService rooms;
  late int keys;
  late int changes;

  setUp(() {
    rtc = FakeRtcService();
    rooms = FakeRoomService();
    (keys, changes) = (0, 0);
  });

  VideoCallController made({Future<VideoCallEntry> Function()? enter}) {
    final call = VideoCallController(
      rtc,
      rooms,
      enter: enter ?? () async => VideoCallEntry(url: 'wss://room', key: 'key ${++keys}'),
      onChange: () => changes++,
    );
    addTearDown(call.dispose);
    return call;
  }

  /// The person in its room, with the operator or not.
  Future<VideoCallController> enter(WidgetTester tester, {bool hasPeer = false}) async {
    final call = made();
    await call.start();
    rooms.link.ready(hasPeer: hasPeer);
    await tester.pump();
    return call;
  }

  /// The two sides talk.
  Future<VideoCallController> talk(WidgetTester tester) async {
    final call = await enter(tester, hasPeer: true);
    rooms.link.say(_offer);
    await tester.pump();
    rtc.connection.move(ConnectionChange.connected);
    await tester.pump();
    expect(call.status, CallStatus.connected);
    return call;
  }

  void leave(WidgetTester tester) => [
    AppLifecycleState.inactive,
    AppLifecycleState.hidden,
    AppLifecycleState.paused,
  ].forEach(tester.binding.handleAppLifecycleStateChanged);

  void comeBack(WidgetTester tester) => [
    AppLifecycleState.hidden,
    AppLifecycleState.inactive,
    AppLifecycleState.resumed,
  ].forEach(tester.binding.handleAppLifecycleStateChanged);

  group('the room', () {
    testWidgets('is entered with the key, and left by whoever closes', (tester) async {
      final call = await enter(tester);
      expect(call.status, CallStatus.waiting);
      expect(rooms.link.entry.key, 'key 1');
      expect(rtc.isConversing, isTrue);
      call.close();
      await tester.pump();
      expect(call.status, CallStatus.ended);
      expect(rooms.link.isClosed, isTrue);
      expect(
        (rtc.camera.isClosed, rtc.microphones.single.isClosed, rtc.isConversing),
        (true, true, false),
      );
    });

    testWidgets('is entered again with the same key after a cut, waiting longer', (tester) async {
      final call = await enter(tester);
      rooms.link.drop();
      await tester.pump();
      expect(call.status, CallStatus.waiting);
      rooms.failure = const SocketException('no network');
      await tester.pump(const Duration(milliseconds: 500));
      expect(rooms.links, hasLength(1));
      await tester.pump(const Duration(seconds: 1));
      expect(rooms.links, hasLength(2));
      expect((rooms.link.entry.key, keys), ('key 1', 1));
    });

    testWidgets('asks for another key once', (tester) async {
      final call = await enter(tester);
      rooms.link.drop(4401);
      await tester.pump();
      expect(rooms.link.entry.key, 'key 2');
      rooms.link.drop(4401);
      await tester.pump();
      expect((call.status, keys), (CallStatus.failed, 2));
    });

    for (final (code, status) in [
      (1000, CallStatus.ended),
      (4001, CallStatus.elsewhere),
      (1008, CallStatus.failed),
    ]) {
      testWidgets('that closes with $code is not entered again', (tester) async {
        final call = await enter(tester);
        rooms.link.drop(code);
        await tester.pump(const Duration(seconds: 10));
        expect((call.status, rooms.links.length), (status, 1));
        expect(rtc.camera.isClosed, isTrue);
      });
    }

    testWidgets('fails with what the server answered, if it gives no key', (tester) async {
      final call = made(enter: () async => throw const HttpException('409'));
      await expectLater(call.start(), throwsA(isA<HttpException>()));
      expect(call.status, CallStatus.failed);
    });
  });

  group('the camera', () {
    for (final (message, status) in [
      ('DOMException, NotAllowedError', CallStatus.denied),
      ('Failed to create new track.', CallStatus.broken),
    ]) {
      testWidgets('that does not open is ${status.name}, and is asked for again', (tester) async {
        rtc.failure = RtcException(message);
        final call = made();
        await call.start();
        expect((call.status, call.isOpen, keys), (status, false, 0));
        await call.start();
        expect((call.status, call.isOpen), (CallStatus.waiting, true));
      });
    }

    testWidgets('goes off if the person hangs up while it opens', (tester) async {
      final call = made();
      final starting = call.start();
      call.close();
      await starting;
      expect((rtc.camera.isClosed, rtc.microphones.single.isClosed), (true, true));
      expect(rooms.links, isEmpty);
    });

    testWidgets('and the microphone go off and on', (tester) async {
      final call = await talk(tester);
      call
        ..mute(isMuted: true)
        ..darken(isDark: true);
      expect((rtc.microphones.single.isMuted, rtc.camera.isDark, call.local), (true, true, null));
      call
        ..mute(isMuted: false)
        ..darken(isDark: false);
      expect((rtc.microphones.single.isMuted, rtc.camera.isDark), (false, false));
      expect(call.local, rtc.camera);
    });

    testWidgets('is off while the app is not on screen, and the sound goes on', (tester) async {
      final call = await talk(tester);
      final before = rtc.camera;
      leave(tester);
      await tester.pump();
      // The operator gets black, and not the last picture.
      expect((before.isDark, before.isClosed), (true, false));
      await tester.pump(const Duration(milliseconds: 300));
      expect((before.isClosed, rtc.connection.shown), (true, null));
      expect(rtc.microphones.single.isClosed, isFalse);
      comeBack(tester);
      await tester.pump();
      expect(rtc.camera, isNot(before));
      expect((rtc.connection.shown, call.status), (rtc.camera, CallStatus.connected));
    });

    testWidgets('that the person turned off comes back off', (tester) async {
      final call = await talk(tester);
      call.darken(isDark: true);
      leave(tester);
      await tester.pump(const Duration(milliseconds: 300));
      comeBack(tester);
      await tester.pump();
      expect(rtc.camera.isDark, isTrue);
    });

    testWidgets('of a photo goes in its place, and then it comes back', (tester) async {
      final call = await talk(tester);
      final lent = await call.lend(isFront: false);
      expect(rtc.connection.shown, lent);
      expect((rtc.camera.isFront, rtc.camera.isForPhoto, call.local), (false, true, null));
      // A cut in the middle shows the same one.
      rooms.link.say('{"type": "peer_joined"}');
      await tester.pump();
      expect(rtc.connections, hasLength(2));
      expect(rtc.connection.shown, lent);
      await call.giveBack(lent);
      expect(rtc.connection.shown, isNull);
      await call.reclaim();
      expect((rtc.camera.isFront, rtc.camera.isForPhoto), (true, false));
      expect((rtc.connection.shown, call.local), (rtc.camera, rtc.camera));
    });

    testWidgets('that does not come back stays off until the person turns it on', (tester) async {
      final call = await talk(tester);
      await call.giveBack(await call.lend(isFront: false));
      rtc.failure = const RtcException('busy');
      await call.reclaim();
      expect((call.isDark, call.status), (true, CallStatus.connected));
      call.darken(isDark: false);
      await tester.pump();
      expect((call.isDark, rtc.connection.shown), (false, rtc.camera));
    });
  });

  group('the connection', () {
    testWidgets('answers the operator, with the paths that came early', (tester) async {
      final call = await enter(tester, hasPeer: true);
      expect(call.status, CallStatus.connecting);
      rooms.link
        ..say(_path('early'))
        ..say(_offer)
        ..say(_path('late'));
      await tester.pump();
      expect(rtc.connection.told, ['answer an offer', 'path early', 'path late']);
      expect(rooms.link.sent.single, RoomMessage.answer('my answer'));
      rtc.connection.tell(const PathFound(NetworkPath('mine', mid: '0', line: 0)));
      await tester.pump();
      expect(rooms.link.sent.last, contains('"candidate":"mine"'));
    });

    testWidgets('goes only by coturn if the room says so', (tester) async {
      final call = made();
      await call.start();
      rooms.link.ready(hasPeer: true, isRelayOnly: true);
      await tester.pump();
      expect(rtc.connection.isRelayOnly, isTrue);
      expect(rtc.connection.servers.single['urls'], ['turn:turn.example']);
    });

    testWidgets('starts from nothing when the operator comes back', (tester) async {
      final call = await talk(tester);
      final before = rtc.connection;
      rooms.link
        ..say('{"type": "peer_joined"}')
        ..say(_offer);
      await tester.pump();
      expect((before.isClosed, rtc.connections.length), (true, 2));
      expect(rtc.connection.told, ['answer an offer']);
      expect(call.status, CallStatus.reconnecting);
    });

    testWidgets('that two meetings ask for at once is the last one', (tester) async {
      await enter(tester, hasPeer: true);
      rooms.link
        ..say('{"type": "peer_joined"}')
        ..say('{"type": "peer_joined"}')
        ..say(_offer);
      await tester.pump();
      expect(rtc.connection.told, ['answer an offer']);
      expect(rtc.connections.where((connection) => !connection.isClosed), hasLength(1));
    });

    testWidgets('ends when the operator leaves, and the person waits', (tester) async {
      final call = await talk(tester);
      rooms.link.say('{"type": "peer_left"}');
      await tester.pump();
      expect(
        (call.status, call.remote, rtc.connection.isClosed),
        (CallStatus.waiting, null, true),
      );
    });

    testWidgets('leaves a short cut alone, and looks for another path in a long one', (
      tester,
    ) async {
      final call = await talk(tester);
      rtc.connection.move(ConnectionChange.cut);
      await tester.pump(const Duration(seconds: 1));
      expect(call.status, CallStatus.reconnecting);
      rtc.connection.move(ConnectionChange.connected);
      await tester.pump(const Duration(seconds: 3));
      expect(rooms.link.sent, isNot(contains(_asksForServers)));

      rtc.connection.move(ConnectionChange.cut);
      await tester.pump();
      await tester.pump(const Duration(seconds: 2));
      expect(rooms.link.sent.last, _asksForServers);
      rooms.link.say(_servers);
      await tester.pump();
      expect(rtc.connection.servers.single['urls'], ['turn:new']);
      expect(rooms.link.sent.last, RoomMessage.offer('my offer'));
      rooms.link.say(_answer);
      await tester.pump();
      expect(rtc.connection.told.last, 'accept an answer');
    });

    testWidgets('leaves a room that does not answer, and enters it again', (tester) async {
      await talk(tester);
      final before = rooms.link;
      rtc.connection.move(ConnectionChange.failed);
      await tester.pump();
      await tester.pump(const Duration(seconds: 4));
      expect((before.isClosed, rooms.links.length, keys), (true, 2, 1));
    });

    testWidgets('leaves its own offer if the two cross', (tester) async {
      await talk(tester);
      rooms.link
        ..say(_servers)
        ..say(_offer)
        ..say(_answer);
      await tester.pump();
      expect(rtc.connection.told.skip(1), ['offer', 'roll back', 'answer an offer']);
    });

    testWidgets('looks for the way again if a signal does not apply', (tester) async {
      await talk(tester);
      rooms.link.say('{"type": "description", "data": {"type": "offer", "sdp": "broken"}}');
      await tester.pump();
      expect(rooms.link.sent.last, _asksForServers);
    });
  });

  testWidgets('the operator is seen, told, and tells', (tester) async {
    final call = await talk(tester);
    expect(changes, 1);
    rtc.connection
      ..tell(const PictureArrived(FakePicture()))
      ..tell(const NoteArrived());
    await tester.pump();
    expect(call.remote, isNotNull);
    expect(changes, 2);
    await call.notifyPeer();
    expect(rtc.connection.told.last, 'note');
  });
}
