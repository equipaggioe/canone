import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image/image.dart' as image;
import 'package:material_ui/material_ui.dart';
import 'package:PIEZA/config/api_base_url.dart';
import 'package:PIEZA/config/call_providers.dart';
import 'package:PIEZA/config/verification_providers.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/data/services/problem.dart';
import 'package:PIEZA/data/services/rtc_service.dart';
import 'package:PIEZA/l10n/app_localizations.dart';
import 'package:PIEZA/routing/call_routes.dart';
import 'package:PIEZA/routing/verification_routes.dart';

import '../../../call_fakes.dart';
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
  late FakeCallRepository repository;
  late FakeRtcService rtc;
  late FakeRoomService rooms;

  setUp(() {
    repository = FakeCallRepository();
    rtc = FakeRtcService()..photo = image.encodeJpg(image.Image(width: 90, height: 160));
    rooms = FakeRoomService();
  });

  Future<void> open(WidgetTester tester) async {
    tester.view.physicalSize = const Size(400, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final sent = verification(status: VerificationStatus.submitted);
    final router = GoRouter(
      initialLocation: VerificationRoutes.verification,
      routes: [...verificationRoutes, ...callRoutes],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      ProviderScope(
        retry: (_, _) => null,
        overrides: [
          apiBaseUrlProvider.overrideWithValue(Uri.parse('https://sample.example')),
          verificationRepositoryProvider.overrideWithValue(
            FakeVerificationRepository(latest: sent),
          ),
          callRepositoryProvider.overrideWithValue(repository),
          rtcServiceProvider.overrideWithValue(rtc),
          roomServiceProvider.overrideWithValue(rooms),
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
    await tester.tap(find.text('Ir a la videollamada'));
    await tester.pumpAndSettle();
  }

  Future<void> tap(WidgetTester tester, Finder finder) async {
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  /// Taps what takes real time: the engine draws the photo, and an isolate encodes it.
  Future<void> tapAndWait(WidgetTester tester, String text, Finder until) async {
    await tester.ensureVisible(find.text(text));
    await tester.pumpAndSettle();
    await tester.tap(find.text(text));
    for (var tries = 0; tries < 50 && until.evaluate().isEmpty; tries++) {
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
      await tester.pump();
    }
    await tester.pumpAndSettle();
  }

  testWidgets('nobody calls while nobody attends, and the screen notices who comes', (
    tester,
  ) async {
    repository.isAttended = false;
    await open(tester);
    expect(find.text('En este momento nadie puede atenderte'), findsOneWidget);
    expect(find.text('Llamar'), findsNothing);
    await _expectAccessible(tester);
    repository.isAttended = true;
    await tester.pump(const Duration(seconds: 20));
    await tester.pump();
    expect(find.text('Llamar'), findsOneWidget);
    await _expectAccessible(tester);
  });

  testWidgets('a person calls, waits, talks and hangs up', (tester) async {
    await open(tester);
    await tap(tester, find.text('Llamar'));
    expect(find.textContaining('te van a atender en un momento'), findsOneWidget);
    expect(repository.entered.single.$2.subjectId, verification().id);
    await _expectAccessible(tester);

    rooms.link.ready(hasPeer: true);
    await tester.pump();
    rtc.connection
      ..move(ConnectionChange.connected)
      ..tell(const PictureArrived(FakePicture()));
    await tester.pumpAndSettle();
    expect(find.text('En llamada'), findsOneWidget);
    expect(find.bySemanticsLabel('La otra persona'), findsOneWidget);
    expect(find.bySemanticsLabel('Tu video'), findsOneWidget);
    await tap(tester, find.byTooltip('Silenciar mi micrófono'));
    await tap(tester, find.byTooltip('Apagar mi cámara'));
    expect((rtc.microphones.single.isMuted, rtc.camera.isDark), (true, true));
    await _expectAccessible(tester);

    // It is not left by mistake.
    await tap(tester, find.byType(BackButton));
    expect(find.text('Para salir, cuelga la llamada.'), findsOneWidget);
    await tap(tester, find.byTooltip('Colgar'));
    expect(find.text('La llamada terminó.'), findsOneWidget);
    expect(repository.ended, [repository.entered.single.$1]);
    expect(rtc.camera.isClosed, isTrue);
    await _expectAccessible(tester);
    await tap(tester, find.byType(BackButton));
    expect(find.text('Ir a la videollamada'), findsOneWidget);
  });

  testWidgets('the photo that the operator asks for is taken in the call', (tester) async {
    await open(tester);
    await tap(tester, find.text('Llamar'));
    rooms.link.ready(hasPeer: true);
    await tester.pump();
    rtc.connection.move(ConnectionChange.connected);
    await tester.pumpAndSettle();
    repository.current = videoCall(id: repository.current!.id, asked: 'id_back');
    rtc.connection.tell(const NoteArrived());
    await tester.pumpAndSettle();
    expect(find.text('Te piden otra foto: Reverso de la identificación'), findsOneWidget);
    await _expectAccessible(tester);

    await tap(tester, find.text('Tomar la foto'));
    expect((rtc.camera.isFront, rtc.camera.isForPhoto), (false, true));
    expect(rtc.connection.shown, rtc.camera);
    await tapAndWait(tester, 'Tomar la foto', find.text('Usar esta foto'));
    await _expectAccessible(tester);
    repository.failure = ProblemException(429, const {});
    await tap(tester, find.text('Usar esta foto'));
    expect(find.textContaining('demasiados intentos'), findsOneWidget);
    await tap(tester, find.text('Usar esta foto'));
    expect(repository.sent, [(repository.current!.id, 'id_back')]);
    expect(find.textContaining('Te piden otra foto'), findsNothing);
    expect(rtc.connection.told.last, 'note');
    expect((rtc.camera.isFront, rtc.camera.isForPhoto), (true, false));
    expect(rtc.connection.shown, rtc.camera);
    await tap(tester, find.byTooltip('Colgar'));
  });

  testWidgets('without the photo, the call gets its camera back', (tester) async {
    repository.current = videoCall(asked: 'id_back');
    await open(tester);
    await tap(tester, find.text('Volver a la llamada'));
    await tap(tester, find.text('Tomar la foto'));
    await tap(tester, find.text('Volver sin tomar la foto'));
    expect((rtc.camera.isFront, rtc.camera.isClosed), (true, false));
    expect(find.textContaining('Te piden otra foto'), findsOneWidget);
    await tap(tester, find.byTooltip('Colgar'));
    expect(rtc.cameras.every((camera) => camera.isClosed), isTrue);
  });

  testWidgets('the last one that attended left just before the call', (tester) async {
    await open(tester);
    repository.isAttended = false;
    await tap(tester, find.text('Llamar'));
    expect(find.text('En este momento nadie puede atenderte'), findsOneWidget);
    expect(rtc.camera.isClosed, isTrue);
  });

  testWidgets('the screen says what to do without the permission', (tester) async {
    await open(tester);
    rtc.failure = const RtcException('DOMException, NotAllowedError');
    await tap(tester, find.text('Llamar'));
    expect(find.textContaining('no tiene permiso'), findsOneWidget);
    await _expectAccessible(tester);
    await tap(tester, find.text('Intentar de nuevo'));
    expect(find.textContaining('te van a atender'), findsOneWidget);
    await tap(tester, find.byTooltip('Colgar'));
  });

  testWidgets('a hang up that the server did not take says so, and the call goes on', (
    tester,
  ) async {
    await open(tester);
    await tap(tester, find.text('Llamar'));
    repository.failure = ProblemException(503, const {});
    await tap(tester, find.byTooltip('Colgar'));
    expect(find.textContaining('falló de nuestro lado'), findsOneWidget);
    await tap(tester, find.text('Volver a la llamada'));
    expect(find.textContaining('te van a atender'), findsOneWidget);
    expect(find.textContaining('falló de nuestro lado'), findsNothing);
    expect({for (final (id, _) in repository.entered) id}, hasLength(1));
    await tap(tester, find.byTooltip('Colgar'));
  });
}
