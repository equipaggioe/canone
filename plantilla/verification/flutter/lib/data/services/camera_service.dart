import 'dart:io';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/widgets.dart';

import '../../domain/models/shot.dart';

/// Why a camera does not open.
enum CameraTrouble {
  /// The person, or who manages the device, did not give the permission.
  denied,

  /// The device has no camera on that side.
  missing,

  /// Anything else: another app has it, or it stopped.
  failed,
}

/// A camera that did not open, or that did not take the photo.
final class CameraTroubleException implements Exception {
  const CameraTroubleException(this.trouble, [this.cause]);

  final CameraTrouble trouble;
  final Object? cause;

  @override
  String toString() => 'CameraTroubleException($trouble: $cause)';
}

/// A camera that is open.
abstract interface class OpenCamera {
  /// What it sees now, as high as its width asks.
  Widget get preview;

  /// A photo of what [preview] shows, as the camera wrote it.
  Future<Uint8List> takePhoto();

  /// Turns it off.
  Future<void> close();
}

/// The cameras of the device.
abstract interface class CameraService {
  /// The camera of [side], open. It calls [onLost] if the camera stops afterwards.
  ///
  /// The first time, the system asks the person for the permission. Throws a
  /// [CameraTroubleException] when it does not open.
  Future<OpenCamera> open(CameraSide side, {required void Function() onLost});
}

/// The [CameraService] of package:camera.
final class DeviceCameraService implements CameraService {
  const DeviceCameraService();

  static const _denied = {
    'CameraAccessDenied',
    'CameraAccessDeniedWithoutPrompt',
    'CameraAccessRestricted',
  };

  @override
  Future<OpenCamera> open(CameraSide side, {required void Function() onLost}) async {
    CameraController? controller;
    try {
      final description = _chosen(await availableCameras(), side);
      // 4K is enough to read a document, and gives the preview and the photo the same shape.
      controller = CameraController(description, ResolutionPreset.ultraHigh, enableAudio: false);
      await controller.initialize();
      return _DeviceCamera(controller, onLost);
    } on CameraException catch (error) {
      await controller?.dispose();
      throw CameraTroubleException(
        _denied.contains(error.code) ? CameraTrouble.denied : CameraTrouble.failed,
        error,
      );
    }
  }

  /// The main camera of [side]. The wide one has a fixed focus in many phones, and blurs a document
  /// held near. Android does not tell the lens, and lists its main camera first.
  static CameraDescription _chosen(List<CameraDescription> cameras, CameraSide side) {
    final direction = switch (side) {
      CameraSide.back => CameraLensDirection.back,
      CameraSide.front => CameraLensDirection.front,
    };
    final facing = [
      for (final camera in cameras)
        if (camera.lensDirection == direction) camera,
    ];
    if (facing.isEmpty) {
      throw const CameraTroubleException(CameraTrouble.missing);
    }
    return facing.firstWhere(
      (camera) => camera.lensType == CameraLensType.wide,
      orElse: () => facing.first,
    );
  }
}

final class _DeviceCamera implements OpenCamera {
  _DeviceCamera(this._controller, this._onLost) {
    _controller.addListener(_watch);
  }

  final CameraController _controller;
  final void Function() _onLost;

  @override
  Widget get preview => CameraPreview(_controller);

  @override
  Future<Uint8List> takePhoto() async {
    try {
      final photo = await _controller.takePicture();
      final file = File(photo.path);
      try {
        return await file.readAsBytes();
      } finally {
        // The plugin leaves the photo of the document in the cache of the app.
        await file.delete();
      }
    } on CameraException catch (error) {
      throw CameraTroubleException(CameraTrouble.failed, error);
    }
  }

  @override
  Future<void> close() {
    _controller.removeListener(_watch);
    return _controller.dispose();
  }

  void _watch() {
    if (_controller.value.hasError) {
      _onLost();
    }
  }
}
