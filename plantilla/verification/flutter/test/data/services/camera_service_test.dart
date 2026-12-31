import 'dart:async';
import 'dart:io';
import 'dart:math';

import 'package:camera_platform_interface/camera_platform_interface.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/data/services/camera_service.dart';
import 'package:PIEZA/domain/models/shot.dart';
import 'package:plugin_platform_interface/plugin_platform_interface.dart';

/// The cameras of a phone, without a phone.
class _FakePlatform extends CameraPlatform with MockPlatformInterfaceMixin {
  _FakePlatform(this.cameras);

  final List<CameraDescription> cameras;
  CameraDescription? opened;
  String? refusal;
  File? photo;
  bool isDisposed = false;

  @override
  Future<List<CameraDescription>> availableCameras() async => cameras;

  @override
  Future<int> createCameraWithSettings(CameraDescription camera, MediaSettings settings) async {
    if (refusal case final code?) {
      throw PlatformException(code: code);
    }
    expect(settings.enableAudio, isFalse);
    opened = camera;
    return 1;
  }

  @override
  Future<void> initializeCamera(int id, {ImageFormatGroup imageFormatGroup = .unknown}) async {}

  @override
  Stream<CameraInitializedEvent> onCameraInitialized(int id) => Stream.value(
    const CameraInitializedEvent(1, 1920, 1080, ExposureMode.auto, true, FocusMode.auto, true),
  );

  @override
  Stream<CameraErrorEvent> onCameraError(int id) => StreamController<CameraErrorEvent>().stream;

  @override
  Stream<DeviceOrientationChangedEvent> onDeviceOrientationChanged() => const Stream.empty();

  @override
  Widget buildPreview(int id) => const SizedBox();

  @override
  Future<XFile> takePicture(int id) async => XFile(photo!.path);

  @override
  Future<void> dispose(int id) async => isDisposed = true;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  CameraDescription camera(String name, CameraLensDirection side, [CameraLensType? lens]) =>
      CameraDescription(
        name: name,
        lensDirection: side,
        sensorOrientation: 90,
        lensType: lens ?? CameraLensType.unknown,
      );

  _FakePlatform use(List<CameraDescription> cameras) =>
      CameraPlatform.instance = _FakePlatform(cameras);

  test('the main camera of the side opens', () async {
    final android = use([
      camera('0', CameraLensDirection.back),
      camera('1', CameraLensDirection.front),
      camera('2', CameraLensDirection.back),
    ]);
    await const DeviceCameraService().open(CameraSide.back, onLost: () {});
    expect(android.opened?.name, '0');
    await const DeviceCameraService().open(CameraSide.front, onLost: () {});
    expect(android.opened?.name, '1');

    final apple = use([
      camera('ultra', CameraLensDirection.back, CameraLensType.ultraWide),
      camera('main', CameraLensDirection.back, CameraLensType.wide),
    ]);
    await const DeviceCameraService().open(CameraSide.back, onLost: () {});
    expect(apple.opened?.name, 'main');
  });

  test('what keeps it from opening is told apart', () async {
    Matcher troubled(CameraTrouble trouble) => throwsA(
      isA<CameraTroubleException>().having((error) => error.trouble, 'trouble', trouble),
    );
    final phone = use([camera('0', CameraLensDirection.back)]);
    await expectLater(
      const DeviceCameraService().open(CameraSide.front, onLost: () {}),
      troubled(CameraTrouble.missing),
    );
    for (final (code, trouble) in [
      ('CameraAccessDenied', CameraTrouble.denied),
      ('CameraAccessDeniedWithoutPrompt', CameraTrouble.denied),
      ('anything', CameraTrouble.failed),
    ]) {
      phone.refusal = code;
      await expectLater(
        const DeviceCameraService().open(CameraSide.back, onLost: () {}),
        troubled(trouble),
      );
    }
  });

  test('a photo does not stay in the device', () async {
    final phone = use([camera('0', CameraLensDirection.back)]);
    final folder = await Directory.systemTemp.createTemp();
    addTearDown(() => folder.delete(recursive: true));
    phone.photo = File('${folder.path}/${Random().nextInt(1000)}.jpg')..writeAsBytesSync([1, 2]);
    final open = await const DeviceCameraService().open(CameraSide.back, onLost: () {});
    expect(await open.takePhoto(), [1, 2]);
    expect(phone.photo!.existsSync(), isFalse);
    await open.close();
    expect(phone.isDisposed, isTrue);
  });
}
