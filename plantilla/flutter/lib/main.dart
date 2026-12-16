import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'l10n/app_localizations.dart';
import 'routing/router.dart';
import 'ui/core/themes/colors.dart';

void main() {
  runApp(const ProviderScope(retry: noRetry, child: App()));
}

/// No retry of a provider that fails: transversal.md only lets a request retry, and only an
/// idempotent one.
Duration? noRetry(int retryCount, Object error) => null;

/// The app: its theme, its languages and its routes.
class App extends ConsumerWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return MaterialApp.router(
      title: 'PRODUCTO',
      theme: ThemeData(colorScheme: ColorTheme.initial.light),
      darkTheme: ThemeData(colorScheme: ColorTheme.initial.dark),
      localizationsDelegates: const [
        AppLocalizations.delegate,
        ...GlobalMaterialLocalizations.delegates,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      routerConfig: ref.watch(routerProvider),
    );
  }
}
