import 'package:go_router/go_router.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../ui/home/widgets/home_screen.dart';
import '../ui/not_found/widgets/not_found_screen.dart';

part 'router.g.dart';

/// The routes of the app, and what a route that does not exist shows.
@riverpod
GoRouter router(Ref ref) {
  final router = GoRouter(
    routes: [GoRoute(path: '/', builder: (_, _) => const HomeScreen())],
    errorBuilder: (_, state) => NotFoundScreen(path: state.uri.path),
  );
  ref.onDispose(router.dispose);
  return router;
}
