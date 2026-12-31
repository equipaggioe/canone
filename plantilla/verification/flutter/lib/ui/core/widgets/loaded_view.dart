import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_localizations.dart';
import '../error_message.dart';
import '../themes/sizes.dart';
import 'error_line.dart';
import 'screen_title.dart';

/// A screen that reads [value]: loading, what failed with a button to try again, or [builder].
class LoadedView<T> extends StatelessWidget {
  const LoadedView({
    required this.title,
    required this.value,
    required this.onRetry,
    required this.builder,
    super.key,
  });

  final String title;

  final AsyncValue<T> value;
  final Future<void> Function() onRetry;

  /// What the list of the screen shows of the value.
  final List<Widget> Function(T value) builder;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final failure = value.isLoading ? null : value.error;
    if (!value.hasValue && failure == null) {
      return Center(child: CircularProgressIndicator(semanticsLabel: l.loading));
    }
    return RefreshIndicator(
      onRefresh: onRetry,
      child: ListView(
        padding: const EdgeInsets.all(Sizes.gutter),
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: Sizes.contentWidth),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                spacing: Sizes.gap,
                children: [
                  ScreenTitle(title),
                  if (failure != null) ...[
                    ErrorLine(errorMessage(l, failure)),
                    OutlinedButton(onPressed: onRetry, child: Text(l.retry)),
                  ],
                  if (value.hasValue) ...builder(value.requireValue),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
