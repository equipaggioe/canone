import 'package:riverpod_annotation/riverpod_annotation.dart';
import 'package:shared_preferences/shared_preferences.dart';

part 'theme_repository.g.dart';

/// The color theme and the mode that the user chose, by their names.
abstract class ThemeRepository {
  /// The name of the color theme chosen, or `null` before the first choice.
  Future<String?> fetchTheme();

  /// The name of the mode chosen, or `null` before the first choice.
  Future<String?> fetchMode();

  /// Saves the name of the color theme chosen.
  Future<void> saveTheme(String name);

  /// Saves the name of the mode chosen.
  Future<void> saveMode(String name);
}

/// A [ThemeRepository] in the preferences of the device.
class PreferencesThemeRepository implements ThemeRepository {
  PreferencesThemeRepository(this._preferences);

  static const _theme = 'theme';
  static const _mode = 'mode';

  final SharedPreferencesAsync _preferences;

  @override
  Future<String?> fetchTheme() => _preferences.getString(_theme);

  @override
  Future<String?> fetchMode() => _preferences.getString(_mode);

  @override
  Future<void> saveTheme(String name) => _preferences.setString(_theme, name);

  @override
  Future<void> saveMode(String name) => _preferences.setString(_mode, name);
}

/// The only source of the choices of the theme.
@Riverpod(keepAlive: true)
ThemeRepository themeRepository(Ref ref) => PreferencesThemeRepository(SharedPreferencesAsync());
