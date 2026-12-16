import 'package:riverpod_annotation/riverpod_annotation.dart';

part 'api_base_url.g.dart';

/// The origin of the server, from `--dart-define=API_BASE_URL`.
const _apiBaseUrl = String.fromEnvironment('API_BASE_URL');

/// The origin of the server that [readApiBaseUrl] read when the app started.
///
/// `main` provides it: the app does not start without one.
@Riverpod(keepAlive: true)
Uri apiBaseUrl(Ref ref) => throw UnimplementedError('main provides the origin of the server.');

/// Reads [value] as the origin of the server, `https://<domain>`, with no path.
///
/// The paths of the OpenAPI already start with `/api`, and the generated client adds them to this
/// address: with `/api` in it, each request would go to `/api/api/...`. Throws an [ArgumentError]
/// when [value] is empty, is not `http` nor `https`, or has a path, a query or a fragment.
Uri readApiBaseUrl([String value = _apiBaseUrl]) {
  final url = Uri.tryParse(value);
  if (url == null || !{'http', 'https'}.contains(url.scheme) || url.host.isEmpty) {
    throw ArgumentError.value(value, 'API_BASE_URL', 'is not the origin of a server');
  }
  if ((url.path.isNotEmpty && url.path != '/') || url.hasQuery || url.hasFragment) {
    throw ArgumentError.value(value, 'API_BASE_URL', 'has a path, a query or a fragment');
  }
  return url.replace(path: '');
}
