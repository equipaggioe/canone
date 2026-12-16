import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import 'config/api_base_url.dart';
import 'l10n/app_localizations.dart';
import 'routing/router.dart';
import 'ui/core/themes/theme_settings_view_model.dart';

void main() {
  final url = readApiBaseUrl();
  runApp(
    ProviderScope(
      retry: noRetry,
      overrides: [apiBaseUrlProvider.overrideWithValue(url)],
      child: const App(),
    ),
  );
}

/// No retry of a provider that fails: transversal.md only lets a request retry, and only an
/// idempotent one.
Duration? noRetry(int retryCount, Object error) => null;

/// The app: its theme, its languages and its routes.
class App extends ConsumerWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = ref.watch(themeSettingsViewModelProvider).value ?? defaultThemeSettings;
    return MaterialApp.router(
      title: 'PRODUCTO',
      theme: ThemeData(colorScheme: theme.colors.light),
      darkTheme: ThemeData(colorScheme: theme.colors.dark),
      themeMode: theme.mode,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        ...GlobalMaterialLocalizations.delegates,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      routerConfig: ref.watch(routerProvider),
    );
  }
}
