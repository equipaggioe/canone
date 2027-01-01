import 'package:freezed_annotation/freezed_annotation.dart';

import '../../data/services/api/api.dart';

part 'call_standing.freezed.dart';

/// What a person finds when it goes to call.
@freezed
sealed class CallStanding with _$CallStanding {
  const factory CallStanding({
    /// Its call that did not end, to come back to it.
    required OwnVideoCall? current,

    /// Whether somebody attends now.
    required bool isAttended,
  }) = _CallStanding;

  const CallStanding._();

  /// Whether the person can call, or come back to its call.
  bool get isOpen => current != null || isAttended;
}
