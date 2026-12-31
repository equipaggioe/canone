import 'dart:math';

import 'package:http/http.dart';
import 'package:http/retry.dart';
import 'package:package_info_plus/package_info_plus.dart';

import 'problem.dart';

/// The only `http.Client` of the app (flutter.md, «Red»): it names the app and its language,
/// repeats an idempotent request that the network or a restart lost, and throws every answer that
/// is not 2xx as a [ProblemException].
///
/// It carries no session: the product adds its own (flutter.md, «Sesión»).
class AppHttpClient extends BaseClient {
  AppHttpClient({required this.language, Client? inner}) : _inner = inner ?? Client();

  /// The language the user sees the app in, read for each request.
  final String Function() language;

  final Client _inner;
  late final _retrying = RetryClient(
    _inner,
    when: (response) => _retried.contains(response.statusCode),
    whenError: (error, _) => error is ClientException,
    delay: (attempt) => _firstWait * (_random.nextDouble() * pow(2, attempt)),
  );
  // transversal.md, «Versión mínima de cliente»: `<piece>/<version>`.
  late final Future<String> _userAgent = PackageInfo.fromPlatform().then(
    (info) => 'PIEZA/${info.version}',
  );

  // transversal.md, «Reintentos»: only an idempotent request, after a network failure or a 502,
  // 503 or 504.
  static const _idempotent = {'GET', 'HEAD', 'OPTIONS', 'PUT', 'DELETE'};
  static const _retried = {502, 503, 504};
  static const _firstWait = Duration(milliseconds: 500);
  static final _random = Random();

  @override
  Future<StreamedResponse> send(BaseRequest request) async {
    request.headers['Accept-Language'] = language();
    request.headers['User-Agent'] = await _userAgent;
    final client = _idempotent.contains(request.method) ? _retrying : _inner;
    final response = await client.send(request);
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return response;
    }
    throw ProblemException.fromResponse(
      response.statusCode,
      response.headers['content-type'],
      await response.stream.bytesToString(),
    );
  }

  @override
  void close() => _retrying.close();
}
