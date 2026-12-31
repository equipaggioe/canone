import 'package:go_router/go_router.dart';

import '../data/services/api/api.dart';
import '../ui/verification/widgets/photo_screen.dart';
import '../ui/verification/widgets/start_screen.dart';
import '../ui/verification/widgets/verification_screen.dart';

/// The paths of the verification.
abstract final class VerificationRoutes {
  static const verification = '/verification';
  static const start = '$verification/start';

  static String photo(IdentityPhoto photo) => '$verification/photos/${photo.value}';
}

/// The routes of the verification, which the router of the app adds to its own.
final verificationRoutes = [
  GoRoute(
    path: VerificationRoutes.verification,
    builder: (_, _) => const VerificationScreen(),
    routes: [
      GoRoute(path: 'start', builder: (_, _) => const StartScreen()),
      GoRoute(
        path: 'photos/:photo',
        builder: (_, state) =>
            PhotoScreen(photo: IdentityPhoto.fromJson(state.pathParameters['photo'])),
      ),
    ],
  ),
];
