import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/config/verification_providers.dart';
import 'package:PIEZA/config/verified.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/ui/verification/view_models/photo_view_model.dart';
import 'package:PIEZA/ui/verification/view_models/start_view_model.dart';
import 'package:PIEZA/ui/verification/view_models/verification_view_model.dart';

import '../../../verification_fakes.dart';

void main() {
  ProviderContainer containerWith(FakeVerificationRepository repository) => ProviderContainer.test(
    retry: (_, _) => null,
    overrides: [verificationRepositoryProvider.overrideWithValue(repository)],
  );

  test('a new verification keeps its id if the form is sent again', () async {
    final repository = FakeVerificationRepository();
    final container = containerWith(repository)..listen(startViewModelProvider, (_, _) {});
    await container.read(startViewModelProvider.future);
    final viewModel = container.read(startViewModelProvider.notifier);
    repository.failure = Exception('the network');
    await expectLater(viewModel.submit('MX', IdentityDocument.passport), throwsException);
    await viewModel.submit('MX', IdentityDocument.passport);
    final (id, sent) = repository.started.single;
    expect(id, hasLength(36));
    expect(
      (sent.document, sent.notice, sent.consent),
      (IdentityDocument.passport, noticeVersion, true),
    );
  });

  test('another document changes the one that is open', () async {
    final open = verification(missing: [IdentityPhoto.face]);
    final repository = FakeVerificationRepository(latest: open);
    final container = containerWith(repository)..listen(startViewModelProvider, (_, _) {});
    await container.read(startViewModelProvider.future);
    await container
        .read(startViewModelProvider.notifier)
        .submit('MX', IdentityDocument.nationalId);
    expect(repository.started.single.$1, open.id);
  });

  test('a photo is kept, dropped and sent, and tells the next one', () async {
    final repository = FakeVerificationRepository(
      latest: verification(missing: [IdentityPhoto.idFront, IdentityPhoto.face]),
    );
    final container = containerWith(repository);
    final provider = photoViewModelProvider(IdentityPhoto.idFront);
    container.listen(provider, (_, _) {});
    final viewModel = container.read(provider.notifier);
    await viewModel.capture(() async => Uint8List(1));
    viewModel.discard();
    expect(container.read(provider), isNull);
    await viewModel.capture(() async => Uint8List(2));
    expect(await viewModel.submit(), IdentityPhoto.face);
    expect(container.read(provider), hasLength(2));
    expect(repository.sent, [IdentityPhoto.idFront]);
  });

  test('it is sent whole, and read again', () async {
    final repository = FakeVerificationRepository(latest: verification());
    final container = containerWith(repository)..listen(verificationViewModelProvider, (_, _) {});
    await container.read(verificationViewModelProvider.future);
    await container.read(verificationViewModelProvider.notifier).submit();
    expect(
      (await container.read(verificationViewModelProvider.future)).latest?.status,
      VerificationStatus.submitted,
    );
    repository.latest = verification(status: VerificationStatus.approved);
    await container.read(verificationViewModelProvider.notifier).refresh();
    expect(
      (await container.read(verificationViewModelProvider.future)).latest?.status,
      VerificationStatus.approved,
    );
  });
}
