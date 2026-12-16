import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:PIEZA/data/repositories/theme_repository.dart';
import 'package:PIEZA/main.dart';
import 'package:PIEZA/ui/core/themes/colors.dart';
import 'package:PIEZA/ui/core/themes/theme_settings_view_model.dart';

import '../../../fake_theme_repository.dart';

void main() {
  ProviderContainer containerWith(FakeThemeRepository repository) => ProviderContainer.test(
    retry: noRetry,
    overrides: [themeRepositoryProvider.overrideWithValue(repository)],
  );

  test('starts with the initial theme in the mode of the system', () async {
    final container = containerWith(FakeThemeRepository());
    expect(await container.read(themeSettingsViewModelProvider.future), defaultThemeSettings);
  });

  test('a name that is no longer a theme falls back to the initial one', () async {
    final container = containerWith(FakeThemeRepository(theme: 'gone', mode: 'dark'));
    final settings = await container.read(themeSettingsViewModelProvider.future);
    expect(settings, (colors: ColorTheme.initial, mode: ThemeMode.dark));
  });

  test('a choice is saved and shown', () async {
    final repository = FakeThemeRepository();
    final container = containerWith(repository);
    await container.read(themeSettingsViewModelProvider.future);
    final viewModel = container.read(themeSettingsViewModelProvider.notifier);
    await viewModel.chooseMode(ThemeMode.light);
    await viewModel.chooseColors(ColorTheme.initial);
    expect(repository.mode, 'light');
    expect(repository.theme, ColorTheme.initial.name);
    expect(container.read(themeSettingsViewModelProvider).value?.mode, ThemeMode.light);
  });
}
