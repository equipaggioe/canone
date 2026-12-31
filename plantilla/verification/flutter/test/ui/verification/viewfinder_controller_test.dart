import 'dart:typed_data';

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/data/services/camera_service.dart';
import 'package:PIEZA/domain/models/shot.dart';
import 'package:PIEZA/ui/verification/viewfinder_controller.dart';

import '../../verification_fakes.dart';

void main() {
  late FakeCameraService service;

  setUp(() => service = FakeCameraService(photo: Uint8List(0)));

  /// Moves the app out of the screen and back, as the system does.
  void leave(WidgetTester tester) {
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
  }

  void comeBack(WidgetTester tester) {
    for (final state in [
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
  }

  testWidgets('the camera is off while the app is not on screen', (tester) async {
    final viewfinder = ViewfinderController(service, CameraSide.back);
    await tester.pump();
    expect(viewfinder.camera, isNotNull);

    leave(tester);
    await tester.pump();
    expect(viewfinder.camera, isNull);
    expect(service.closed, 1);

    comeBack(tester);
    await tester.pump();
    expect(viewfinder.camera, isNotNull);
    expect(service.opened, hasLength(2));
    viewfinder.dispose();
    expect(service.closed, 2);
  });

  testWidgets('the dialog of the permission does not open the camera again', (tester) async {
    service.trouble = CameraTrouble.denied;
    final viewfinder = ViewfinderController(service, CameraSide.back);
    await tester.pump();
    expect(viewfinder.trouble, CameraTrouble.denied);

    service.trouble = null;
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    expect(service.opened, isEmpty);

    // Whoever comes back from the settings does see it open.
    leave(tester);
    comeBack(tester);
    await tester.pump();
    expect(viewfinder.trouble, isNull);
    expect(viewfinder.camera, isNotNull);
    viewfinder.dispose();
  });

  testWidgets('another side opens its camera, and the same one does not', (tester) async {
    final viewfinder = ViewfinderController(service, CameraSide.back);
    await tester.pump();
    viewfinder.side = CameraSide.back;
    await tester.pump();
    expect(service.opened, [CameraSide.back]);
    viewfinder.side = CameraSide.front;
    await tester.pump();
    expect(service.opened, [CameraSide.back, CameraSide.front]);
    expect(service.closed, 1);
    viewfinder.dispose();
  });

  testWidgets('a camera that stops says so', (tester) async {
    final viewfinder = ViewfinderController(service, CameraSide.back);
    await tester.pump();
    service.lose();
    await tester.pump();
    expect((viewfinder.trouble, viewfinder.camera), (CameraTrouble.failed, null));
    viewfinder.dispose();
  });

  testWidgets('a camera that opens after the screen closed is turned off', (tester) async {
    ViewfinderController(service, CameraSide.back).dispose();
    await tester.pump();
    expect(service.opened.length, service.closed);
  });
}
