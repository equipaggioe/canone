import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Runs [command] with [action], from a tap: the command keeps what failed, and the view shows it
/// from its state, so it does not leave here. The value, or null if it failed.
Future<T?> runCommand<T>(
  WidgetRef ref,
  Mutation<void> command,
  Future<T> Function(MutationTransaction transaction) action,
) async {
  T? value;
  try {
    await command.run(ref, (transaction) async => value = await action(transaction));
  } on Exception {
    // The state of the command holds it, and the view shows it under the control that tried.
  }
  return value;
}
