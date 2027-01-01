import 'dart:typed_data';

import 'package:flutter/widgets.dart';

import '../../data/services/camera_service.dart';
import '../../data/services/rtc_service.dart';
import '../../domain/models/shot.dart';
import 'video_call_controller.dart';

/// The cameras of a photo that is taken during a call: the operator sees what the person aims at
/// (flutter.md, «Videollamada»).
final class LentCameraService implements CameraService {
  const LentCameraService(this._call);

  final VideoCallController _call;

  @override
  Future<OpenCamera> open(CameraSide side, {required void Function() onLost}) => _translate(
    () async => _LentCamera(_call, await _call.lend(isFront: side == CameraSide.front)),
  );
}

Future<T> _translate<T>(Future<T> Function() body) async {
  try {
    return await body();
  } on RtcException catch (error) {
    throw CameraTroubleException(
      error.isDenied ? CameraTrouble.denied : CameraTrouble.failed,
      error,
    );
  }
}

final class _LentCamera implements OpenCamera {
  const _LentCamera(this._call, this._camera);

  final VideoCallController _call;
  final CallCamera _camera;

  @override
  Widget get preview => _camera.preview;

  @override
  Future<Uint8List> takePhoto() => _translate(_camera.takePhoto);

  @override
  Future<void> close() => _call.giveBack(_camera);
}
