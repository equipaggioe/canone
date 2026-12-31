import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../../../config/verification_providers.dart';
import '../../../domain/models/verifications.dart';

part 'verification_view_model.g.dart';

/// The verification of the person: its photos while it is open, and what was decided.
@riverpod
class VerificationViewModel extends _$VerificationViewModel {
  static final send = Mutation<void>(label: 'submitVerification');

  @override
  Future<Verifications> build() => ref.watch(verificationsProvider.future);

  /// Sends the verification that is open to whoever decides.
  Future<void> submit() async {
    await ref.read(verificationRepositoryProvider).submit(state.requireValue.open!.id);
    ref.invalidate(verificationsProvider);
  }

  /// Reads it again: whoever decides may have answered.
  Future<void> refresh() => ref.refresh(verificationsProvider.future);
}
