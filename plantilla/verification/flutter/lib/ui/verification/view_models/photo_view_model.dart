import 'dart:typed_data';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../../../config/verification_providers.dart';
import '../../../data/services/api/api.dart';

part 'photo_view_model.g.dart';

/// The photo that was taken, which the person looks at before sending it; null while there is none.
@riverpod
class PhotoViewModel extends _$PhotoViewModel {
  static final take = Mutation<void>(label: 'takePhoto');
  static final send = Mutation<void>(label: 'sendPhoto');

  @override
  Uint8List? build(IdentityPhoto photo) {
    // It keeps them while the screen is open, and a change of them does not lose the photo.
    ref.listen(verificationsProvider, (_, _) {});
    return null;
  }

  /// Shows what [camera] takes.
  Future<void> capture(Future<Uint8List> Function() camera) async {
    final taken = await camera();
    if (ref.mounted) {
      state = taken;
    }
  }

  /// Drops the photo, to take another.
  void discard() => state = null;

  /// Sends the photo. The next one the verification lacks, or null with all of them.
  Future<IdentityPhoto?> submit() async {
    final open = (await ref.read(verificationsProvider.future)).open!;
    await ref.read(verificationRepositoryProvider).sendPhoto(open.id, photo, state!);
    ref.invalidate(verificationsProvider);
    return (await ref.read(verificationsProvider.future)).open?.missing.firstOrNull;
  }
}
