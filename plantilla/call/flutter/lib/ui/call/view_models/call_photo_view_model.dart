import 'dart:typed_data';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../../../config/call_providers.dart';

part 'call_photo_view_model.g.dart';

/// The photo that the operator asked for in the call [callId]; null until the person takes it.
@riverpod
class CallPhotoViewModel extends _$CallPhotoViewModel {
  static final take = Mutation<void>(label: 'takeCallPhoto');
  static final send = Mutation<void>(label: 'sendCallPhoto');

  @override
  Uint8List? build(String callId, String photo) => null;

  /// Shows what [camera] takes.
  Future<void> capture(Future<Uint8List> Function() camera) async {
    final taken = await camera();
    if (ref.mounted) {
      state = taken;
    }
  }

  /// Drops the photo, to take another.
  void discard() => state = null;

  Future<void> submit() => ref.read(callRepositoryProvider).sendPhoto(callId, photo, state!);
}
