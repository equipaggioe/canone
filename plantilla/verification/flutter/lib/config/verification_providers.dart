import 'package:flutter/widgets.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../data/repositories/verification_repository.dart';
import '../data/services/api/api.dart';
import '../data/services/app_http_client.dart';
import '../data/services/camera_service.dart';
import '../domain/models/verifications.dart';
import '../l10n/app_localizations.dart';
import 'api_base_url.dart';

part 'verification_providers.g.dart';

/// The only `http.Client` of the app. An app that already has its own uses it here, with its
/// session.
@Riverpod(keepAlive: true)
AppHttpClient httpClient(Ref ref) {
  final client = AppHttpClient(
    language: () => basicLocaleListResolution(
      WidgetsBinding.instance.platformDispatcher.locales,
      AppLocalizations.supportedLocales,
    ).toLanguageTag(),
  );
  ref.onDispose(client.close);
  return client;
}

/// The only source of the verifications.
@Riverpod(keepAlive: true)
VerificationRepository verificationRepository(Ref ref) => RemoteVerificationRepository(
  VerificationsClient(ref.watch(httpClientProvider), baseUrl: ref.watch(apiBaseUrlProvider)),
);

/// What the screens of the verification share while one of them is open.
@riverpod
Future<Verifications> verifications(Ref ref) => ref.watch(verificationRepositoryProvider).fetch();

/// The cameras of the device.
@Riverpod(keepAlive: true)
CameraService cameraService(Ref ref) => const DeviceCameraService();
