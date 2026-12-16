import 'package:PIEZA/data/repositories/theme_repository.dart';

/// A [ThemeRepository] in memory.
class FakeThemeRepository implements ThemeRepository {
  FakeThemeRepository({this.theme, this.mode});

  /// The name of the color theme saved.
  String? theme;

  /// The name of the mode saved.
  String? mode;

  @override
  Future<String?> fetchTheme() async => theme;

  @override
  Future<String?> fetchMode() async => mode;

  @override
  Future<void> saveTheme(String name) async => theme = name;

  @override
  Future<void> saveMode(String name) async => mode = name;
}
