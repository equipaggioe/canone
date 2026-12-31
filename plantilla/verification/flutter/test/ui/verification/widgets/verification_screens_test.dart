import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image/image.dart' as image;
import 'package:material_ui/material_ui.dart';
import 'package:PIEZA/config/api_base_url.dart';
import 'package:PIEZA/config/verification_providers.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/data/services/camera_service.dart';
import 'package:PIEZA/data/services/problem.dart';
import 'package:PIEZA/domain/models/shot.dart';
import 'package:PIEZA/l10n/app_localizations.dart';
import 'package:PIEZA/routing/verification_routes.dart';

import '../../../verification_fakes.dart';

/// flutter.md, «Accesibilidad»: 4.5:1 also for large text.
class _TextContrastGuideline extends MinimumTextContrastGuideline {
  const _TextContrastGuideline();

  @override
  double targetContrastRatio(double? fontSize, {required bool bold}) => 4.5;
}

Future<void> _expectAccessible(WidgetTester tester) async {
  await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
  await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
  await expectLater(tester, meetsGuideline(const _TextContrastGuideline()));
}

void main() {
  late FakeVerificationRepository repository;
  late FakeCameraService camera;

  setUp(() {
    repository = FakeVerificationRepository();
    camera = FakeCameraService(photo: image.encodeJpg(image.Image(width: 90, height: 160)));
  });

  Future<void> open(WidgetTester tester, {String at = VerificationRoutes.verification}) async {
    tester.view.physicalSize = const Size(400, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final router = GoRouter(initialLocation: at, routes: verificationRoutes);
    addTearDown(router.dispose);
    await tester.pumpWidget(
      ProviderScope(
        retry: (_, _) => null,
        overrides: [
          apiBaseUrlProvider.overrideWithValue(Uri.parse('https://sample.example')),
          verificationRepositoryProvider.overrideWithValue(repository),
          cameraServiceProvider.overrideWithValue(camera),
        ],
        child: MaterialApp.router(
          routerConfig: router,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            ...GlobalMaterialLocalizations.delegates,
          ],
          supportedLocales: AppLocalizations.supportedLocales,
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  /// Taps what takes real time: the engine draws the photo, and an isolate encodes it.
  Future<void> tapAndWait(WidgetTester tester, String text, Finder until) async {
    await tester.tap(find.text(text));
    for (var tries = 0; tries < 50 && until.evaluate().isEmpty; tries++) {
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
      await tester.pump();
    }
    await tester.pumpAndSettle();
  }

  testWidgets('a person picks its document, takes each photo and sends them', (tester) async {
    await open(tester);
    await _expectAccessible(tester);
    await tester.tap(find.text('Empezar'));
    await tester.pumpAndSettle();

    final next = find.widgetWithText(FilledButton, 'Continuar');
    await tester.tap(find.text('Identificación oficial'));
    await tester.pumpAndSettle();
    expect(tester.widget<FilledButton>(next).enabled, isFalse);
    await tester.tap(find.textContaining('Acepto que usen'));
    await tester.pumpAndSettle();
    await _expectAccessible(tester);
    await tester.tap(next);
    await tester.pumpAndSettle();
    expect(find.text('Falta'), findsNWidgets(3));
    await _expectAccessible(tester);

    await tester.tap(next);
    await tester.pumpAndSettle();
    for (final title in ['Frente de la identificación', 'Reverso de la identificación', 'Cara']) {
      expect(find.text(title), findsOneWidget);
      await _expectAccessible(tester);
      await tapAndWait(tester, 'Tomar la foto', find.text('Usar esta foto'));
      await _expectAccessible(tester);
      await tester.tap(find.text('Usar esta foto'));
      await tester.pumpAndSettle();
    }
    // The two sides of the document do not close the camera between them.
    expect(camera.opened, [CameraSide.back, CameraSide.front]);
    expect(camera.closed, 2);

    await tester.tap(find.text('Enviar a revisión'));
    await tester.pumpAndSettle();
    expect(find.text('Estamos revisando tus fotos'), findsOneWidget);
    await _expectAccessible(tester);
  });

  testWidgets('a photo is taken again, and one refused stays with its reason', (tester) async {
    repository.latest = verification(missing: [IdentityPhoto.idFront]);
    await open(tester, at: VerificationRoutes.photo(IdentityPhoto.idFront));
    await tapAndWait(tester, 'Tomar la foto', find.text('Usar esta foto'));
    await tester.tap(find.text('Repetir'));
    await tester.pumpAndSettle();
    expect(repository.sent, isEmpty);
    await tapAndWait(tester, 'Tomar la foto', find.text('Usar esta foto'));
    repository.failure = ProblemException(429, const {});
    await tester.tap(find.text('Usar esta foto'));
    await tester.pumpAndSettle();
    expect(find.textContaining('demasiados intentos'), findsOneWidget);
    expect(find.text('Usar esta foto'), findsOneWidget);
  });

  for (final (trouble, text) in [
    (CameraTrouble.denied, 'no tiene permiso'),
    (CameraTrouble.missing, 'no tiene la cámara'),
    (CameraTrouble.failed, 'no responde'),
  ]) {
    testWidgets('the screen says what to do when the camera is ${trouble.name}', (tester) async {
      repository.latest = verification(missing: [IdentityPhoto.idFront]);
      camera.trouble = trouble;
      await open(tester, at: VerificationRoutes.photo(IdentityPhoto.idFront));
      expect(find.textContaining(text), findsOneWidget);
      await _expectAccessible(tester);
      camera.trouble = null;
      await tester.tap(find.text('Intentar de nuevo'));
      await tester.pumpAndSettle();
      expect(find.text('Tomar la foto'), findsOneWidget);
    });
  }

  for (final (name, latest, approved, text) in [
    (
      'returned',
      verification(
        status: VerificationStatus.returned,
        reason: 'La foto está borrosa',
        missing: [IdentityPhoto.idBack],
      ),
      null,
      'La foto está borrosa',
    ),
    (
      'rejected',
      verification(status: VerificationStatus.rejected, reason: 'No es la misma cara'),
      null,
      'No es la misma cara',
    ),
    (
      'approved',
      verification(status: VerificationStatus.approved),
      verification(expiresAt: DateTime.utc(2027, 12, 30, 12)),
      'Vale hasta el 30 de diciembre de 2027.',
    ),
    ('expired', verification(status: VerificationStatus.approved), null, 'Tu verificación venció'),
    (
      'waiting, with one that holds',
      verification(status: VerificationStatus.submitted),
      verification(status: VerificationStatus.approved),
      'Tu verificación anterior sigue valiendo.',
    ),
  ]) {
    testWidgets('the screen says that it is $name', (tester) async {
      repository
        ..latest = latest
        ..approved = approved;
      await open(tester);
      expect(find.text(text), findsOneWidget);
      await _expectAccessible(tester);
    });
  }

  testWidgets('what does not load says why, and loads again', (tester) async {
    repository.failure = ProblemException(500, const {'traceId': 'abc'});
    await open(tester);
    expect(find.textContaining('abc'), findsOneWidget);
    await tester.tap(find.text('Intentar de nuevo'));
    await tester.pumpAndSettle();
    expect(find.text('Empezar'), findsOneWidget);
  });
}
