import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart';
import 'package:material_ui/material_ui.dart';

import 'config/api_base_url.dart';
import 'config/verification_providers.dart';
import 'data/services/app_http_client.dart';
import 'main.dart';
import 'routing/call_routes.dart';
import 'routing/router.dart';
import 'routing/verification_routes.dart';

/// The app of the test: it opens on the verification, with the session of seed.py.
void main() {
  final url = readApiBaseUrl();
  runApp(
    ProviderScope(
      retry: noRetry,
      overrides: [
        apiBaseUrlProvider.overrideWithValue(url),
        httpClientProvider.overrideWithValue(
          AppHttpClient(language: () => 'es', inner: _SessionClient(url)),
        ),
        routerProvider.overrideWith(
          (_) => GoRouter(
            initialLocation: VerificationRoutes.verification,
            routes: [...verificationRoutes, ...callRoutes],
          ),
        ),
      ],
      child: const App(),
    ),
  );
}

/// The session of the web, which lasts longer than an access token: the server takes it from
/// whoever says that it is its own web.
class _SessionClient extends BaseClient {
  _SessionClient(this._url);

  final Uri _url;
  final _inner = Client();

  @override
  Future<StreamedResponse> send(BaseRequest request) {
    request.headers['Cookie'] = '__Host-session=${const String.fromEnvironment('SESSION')}';
    request.headers['Origin'] = 'https://${_url.authority}';
    return _inner.send(request);
  }
}
