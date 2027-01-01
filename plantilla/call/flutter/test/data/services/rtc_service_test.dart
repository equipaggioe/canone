import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/data/services/rtc_service.dart';

void main() {
  final messenger = TestWidgetsFlutterBinding.ensureInitialized().defaultBinaryMessenger;
  const plugin = MethodChannel('FlutterWebRTC.Method');
  late List<MethodCall> calls;

  setUp(() {
    calls = [];
    messenger.setMockMethodCallHandler(plugin, (call) async {
      calls.add(call);
      if (call.method != 'getUserMedia') {
        return null;
      }
      final constraints = (call.arguments as Map)['constraints'] as Map;
      Map<String, Object> track(String kind) => {
        'id': kind,
        'label': kind,
        'kind': kind,
        'enabled': true,
      };
      return {
        'streamId': 'a-stream',
        'audioTracks': [if (constraints['audio'] == true) track('audio')],
        'videoTracks': [track('video')],
      };
    });
  });

  tearDown(() => messenger.setMockMethodCallHandler(plugin, null));

  Map<Object?, Object?> video() {
    final asked = calls.lastWhere((call) => call.method == 'getUserMedia').arguments as Map;
    return (asked['constraints'] as Map)['video'] as Map;
  }

  test('a call asks for a small picture, and a photo for a large one', () async {
    const service = DeviceRtcService();
    final (camera, microphone) = await service.openMedia();
    // The plugin of Android reads the size only as a number.
    expect(video(), {'facingMode': 'user', 'width': 640, 'height': 480, 'frameRate': 20});
    await camera.close();
    // The microphone goes on in the same stream.
    expect(calls.map((call) => call.method), isNot(contains('streamDispose')));
    await microphone.close();
    expect(calls.last.method, 'streamDispose');

    await service.openCamera(isFront: false, isForPhoto: true);
    expect(video(), {'facingMode': 'environment', 'width': 3840, 'height': 2160, 'frameRate': 20});
  });

  test('a permission that was not given says so', () async {
    messenger.setMockMethodCallHandler(
      plugin,
      (call) async => call.method == 'getUserMedia'
          ? throw PlatformException(code: 'getUserMedia', message: 'DOMException, NotAllowedError')
          : null,
    );
    await expectLater(
      const DeviceRtcService().openMedia(),
      throwsA(isA<RtcException>().having((error) => error.isDenied, 'isDenied', isTrue)),
    );
  });
}
