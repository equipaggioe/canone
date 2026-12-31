import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_localizations.dart';
import '../error_message.dart';
import '../themes/sizes.dart';
import 'error_line.dart';

/// The main button of a screen: it waits while [command] runs, and says under itself what failed.
class CommandButton extends ConsumerWidget {
  const CommandButton({
    required this.command,
    required this.label,
    required this.onPressed,
    super.key,
  });

  final Mutation<void> command;
  final String label;

  /// Null disables the button.
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(command);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.tight,
      children: [
        FilledButton(
          onPressed: state.isPending ? null : onPressed,
          child: Text(label, textAlign: TextAlign.center),
        ),
        if (state case MutationError(:final error))
          ErrorLine(errorMessage(AppLocalizations.of(context), error)),
      ],
    );
  }
}
