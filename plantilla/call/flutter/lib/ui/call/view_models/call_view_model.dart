import 'dart:async';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';
import 'package:uuid/uuid.dart';

import '../../../config/call_providers.dart';
import '../../../data/services/api/api.dart';
import '../../../domain/models/call_standing.dart';

part 'call_view_model.g.dart';

/// The call of the person about [subjectId]: whether it can start, and what the server keeps of it.
@riverpod
class CallViewModel extends _$CallViewModel {
  static final start = Mutation<void>(label: 'startCall');
  static final hangUp = Mutation<void>(label: 'hangUp');

  /// How often it asks whether somebody attends, for whoever found nobody.
  static const _again = Duration(seconds: 20);

  /// The id of the next call. It stays the same until the server says what became of it.
  String _next = const Uuid().v4();
  Timer? _timer;

  @override
  Future<CallStanding> build(CallReason reason, String? subjectId) async {
    ref.onDispose(() => _timer?.cancel());
    final standing = await ref.watch(callRepositoryProvider).fetch(reason);
    _wait(standing);
    return standing;
  }

  String get _id => state.value?.current?.id ?? _next;

  /// Starts the call or comes back to it: the key of the person, each time another one.
  Future<VideoCallEntry> enter() {
    final current = state.value?.current;
    return ref
        .read(callRepositoryProvider)
        .enter(
          _id,
          VideoCallPut(
            reason: current?.reason ?? reason,
            subjectId: current == null ? subjectId : current.subjectId,
          ),
        );
  }

  /// Hangs up, for both.
  Future<void> end() async {
    await ref.read(callRepositoryProvider).end(_id);
    await refresh();
  }

  /// Asks again. What fails leaves what the screen shows: the next time tells.
  Future<void> refresh() async {
    try {
      final standing = await ref.read(callRepositoryProvider).fetch(reason);
      if (!ref.mounted) {
        return;
      }
      if (standing.current == null) {
        _next = const Uuid().v4();
      }
      state = AsyncData(standing);
      _wait(standing);
    } on Exception {
      if (ref.mounted && state.value != null) {
        _wait(state.requireValue);
      }
    }
  }

  void _wait(CallStanding standing) {
    _timer?.cancel();
    _timer = standing.isOpen ? null : Timer(_again, () => unawaited(refresh()));
  }
}
