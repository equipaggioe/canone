import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';
import 'package:uuid/uuid.dart';

import '../../../config/verification_providers.dart';
import '../../../config/verified.dart';
import '../../../data/services/api/api.dart';
import '../../../domain/models/verifications.dart';

part 'start_view_model.g.dart';

/// The document the person picks, for a new verification or for the one still open.
@riverpod
class StartViewModel extends _$StartViewModel {
  static final start = Mutation<void>(label: 'startVerification');

  // It stays the same if the person sends the form again.
  final _id = const Uuid().v4();

  @override
  Future<Verifications> build() => ref.watch(verificationsProvider.future);

  /// Starts a verification with [document] of [country], which the person consents to.
  Future<void> submit(String country, IdentityDocument document) async {
    final open = state.requireValue.open;
    await ref
        .read(verificationRepositoryProvider)
        .start(
          open?.id ?? _id,
          VerificationPut(
            country: country,
            document: document,
            notice: noticeVersion,
            consent: true,
          ),
        );
    ref.invalidate(verificationsProvider);
  }
}
