import 'package:material_ui/material_ui.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../../../data/repositories/theme_repository.dart';
import 'colors.dart';

part 'theme_settings_view_model.g.dart';

/// The color theme and the mode that the app shows.
typedef ThemeSettings = ({ColorTheme colors, ThemeMode mode});

/// What the app shows before the user chooses: the initial theme, in the mode of the system.
const ThemeSettings defaultThemeSettings = (colors: ColorTheme.initial, mode: ThemeMode.system);

/// The theme that the user chose, and the choice of another.
@Riverpod(keepAlive: true)
class ThemeSettingsViewModel extends _$ThemeSettingsViewModel {
  @override
  Future<ThemeSettings> build() async {
    final repository = ref.watch(themeRepositoryProvider);
    final colors = ColorTheme.values.asNameMap()[await repository.fetchTheme()];
    final mode = ThemeMode.values.asNameMap()[await repository.fetchMode()];
    return (
      colors: colors ?? defaultThemeSettings.colors,
      mode: mode ?? defaultThemeSettings.mode,
    );
  }

  /// Saves the color theme that the user chose and shows it.
  Future<void> chooseColors(ColorTheme colors) async {
    await ref.read(themeRepositoryProvider).saveTheme(colors.name);
    state = AsyncData((colors: colors, mode: (state.value ?? defaultThemeSettings).mode));
  }

  /// Saves the mode that the user chose and shows it.
  Future<void> chooseMode(ThemeMode mode) async {
    await ref.read(themeRepositoryProvider).saveMode(mode.name);
    state = AsyncData((colors: (state.value ?? defaultThemeSettings).colors, mode: mode));
  }
}
