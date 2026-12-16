import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/data/repositories/theme_repository.dart';
import 'package:PIEZA/main.dart';
import 'package:PIEZA/routing/router.dart';
import 'package:PIEZA/ui/home/widgets/home_screen.dart';
import 'package:PIEZA/ui/not_found/widgets/not_found_screen.dart';

import 'fake_theme_repository.dart';

void main() {
  Future<ProviderContainer> pumpApp(WidgetTester tester) async {
    await tester.pumpWidget(
      ProviderScope(
        retry: noRetry,
        overrides: [themeRepositoryProvider.overrideWithValue(FakeThemeRepository())],
        child: const App(),
      ),
    );
    await tester.pumpAndSettle();
    return ProviderScope.containerOf(tester.element(find.byType(App)));
  }

  testWidgets('opens on the home screen', (tester) async {
    await pumpApp(tester);
    expect(find.byType(HomeScreen), findsOneWidget);
  });

  testWidgets('a route that does not exist shows the not found screen', (tester) async {
    final container = await pumpApp(tester);
    container.read(routerProvider).go('/nowhere');
    await tester.pumpAndSettle();
    expect(find.byType(NotFoundScreen), findsOneWidget);
    expect(find.text('No existe la página /nowhere.'), findsOneWidget);
  });
}
