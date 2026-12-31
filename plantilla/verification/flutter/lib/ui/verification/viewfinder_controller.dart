import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/widgets.dart';

import '../../data/services/camera_service.dart';
import '../../data/services/photo_editor.dart';
import '../../domain/models/shot.dart';

/// The camera of a screen: it opens with the screen, turns off while the app is not on screen, and
/// closes with [dispose].
class ViewfinderController extends ChangeNotifier with WidgetsBindingObserver {
  ViewfinderController(this._service, this._side) {
    WidgetsBinding.instance.addObserver(this);
    unawaited(open());
  }

  final CameraService _service;
  CameraSide _side;
  OpenCamera? _camera;
  CameraTrouble? _trouble;
  // The last call to open: what an earlier one brings no longer counts.
  int _attempt = 0;
  bool _isAway = false;

  /// The camera, once it is open.
  OpenCamera? get camera => _camera;

  /// Why it did not open, or null while it opens and when it is open.
  CameraTrouble? get trouble => _trouble;

  /// The side it looks at. Another photo of the same side does not close the camera.
  CameraSide get side => _side;

  set side(CameraSide value) {
    if (value != _side) {
      _side = value;
      unawaited(open());
    }
  }

  /// Opens the camera, also again after it failed.
  Future<void> open() async {
    final attempt = ++_attempt;
    _trouble = null;
    await _close();
    if (attempt != _attempt) {
      return;
    }
    try {
      final camera = await _service.open(_side, onLost: () => _lose(attempt));
      if (attempt != _attempt) {
        return await camera.close();
      }
      _camera = camera;
    } on CameraTroubleException catch (error) {
      if (attempt != _attempt) {
        return;
      }
      _trouble = error.trouble;
    }
    notifyListeners();
  }

  /// A photo of what the screen shows of the camera, with [ratio].
  Future<Uint8List> takePhoto(double ratio) async =>
      croppedPhoto(await _camera!.takePhoto(), ratio);

  // The dialog of the permission makes the app inactive, not hidden: it does not get here.
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.hidden && !_isAway) {
      _isAway = true;
      _attempt++;
      unawaited(_close());
    } else if (state == AppLifecycleState.resumed && _isAway) {
      _isAway = false;
      unawaited(open());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _attempt++;
    unawaited(_camera?.close());
    _camera = null;
    super.dispose();
  }

  Future<void> _close() async {
    final camera = _camera;
    _camera = null;
    notifyListeners();
    await camera?.close();
  }

  void _lose(int attempt) {
    if (attempt == _attempt) {
      _attempt++;
      _trouble = CameraTrouble.failed;
      unawaited(_close());
    }
  }
}
