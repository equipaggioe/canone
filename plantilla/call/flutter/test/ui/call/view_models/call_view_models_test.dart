import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/config/call_providers.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/ui/call/view_models/call_photo_view_model.dart';
import 'package:PIEZA/ui/call/view_models/call_view_model.dart';

import '../../../call_fakes.dart';

void main() {
  final provider = callViewModelProvider(CallReason.verification, 'a-subject');

  ProviderContainer containerWith(FakeCallRepository repository) => ProviderContainer.test(
    retry: (_, _) => null,
    overrides: [callRepositoryProvider.overrideWithValue(repository)],
  );

  test('a call keeps its id until the server says what became of it', () async {
    final repository = FakeCallRepository();
    final container = containerWith(repository)..listen(provider, (_, _) {});
    await container.read(provider.future);
    final viewModel = container.read(provider.notifier);
    repository.failure = Exception('the network');
    await expectLater(viewModel.enter(), throwsException);
    expect(await viewModel.enter(), entry);
    await viewModel.enter();
    final ids = {for (final (id, _) in repository.entered) id};
    expect(ids, hasLength(1));
    expect(
      repository.entered.first.$2,
      const VideoCallPut(reason: CallReason.verification, subjectId: 'a-subject'),
    );

    await viewModel.end();
    expect(repository.ended, [ids.single]);
    await viewModel.enter();
    expect(repository.entered.last.$1, isNot(ids.single));
  });

  test('the call that is open goes on, about what it was', () async {
    final open = videoCall();
    final repository = FakeCallRepository(current: open, isAttended: false);
    final container = containerWith(repository)..listen(provider, (_, _) {});
    expect((await container.read(provider.future)).isOpen, isTrue);
    await container.read(provider.notifier).enter();
    expect(repository.entered.single.$1, open.id);
    expect(repository.entered.single.$2.subjectId, open.subjectId);
  });

  test('what fails to be read again leaves what there was', () async {
    final repository = FakeCallRepository();
    final container = containerWith(repository)..listen(provider, (_, _) {});
    await container.read(provider.future);
    repository.failure = Exception('the network');
    await container.read(provider.notifier).refresh();
    expect(container.read(provider).requireValue.isAttended, isTrue);
  });

  test('the photo is kept, dropped and sent', () async {
    final repository = FakeCallRepository();
    final container = containerWith(repository);
    final photo = callPhotoViewModelProvider('a-call', 'id_back');
    container.listen(photo, (_, _) {});
    final viewModel = container.read(photo.notifier);
    await viewModel.capture(() async => Uint8List(1));
    viewModel.discard();
    expect(container.read(photo), isNull);
    await viewModel.capture(() async => Uint8List(2));
    await viewModel.submit();
    expect(repository.sent, [('a-call', 'id_back')]);
  });
}
