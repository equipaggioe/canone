import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart';
import 'package:http/testing.dart';
import 'package:PIEZA/data/services/app_http_client.dart';
import 'package:PIEZA/data/services/problem.dart';
import 'package:package_info_plus/package_info_plus.dart';

void main() {
  setUp(
    () => PackageInfo.setMockInitialValues(
      appName: '',
      packageName: '',
      version: '1.2.3',
      buildNumber: '',
      buildSignature: '',
    ),
  );

  final url = Uri.parse('https://sample.example/api/x');

  test('it names the app and its language', () async {
    late Map<String, String> headers;
    final inner = MockClient((request) async {
      headers = request.headers;
      return Response('', 204);
    });
    await AppHttpClient(language: () => 'es', inner: inner).get(url);
    expect((headers['User-Agent'], headers['Accept-Language']), ('PIEZA/1.2.3', 'es'));
  });

  test('only what is idempotent is repeated', () async {
    var calls = 0;
    final client = AppHttpClient(
      language: () => 'es',
      inner: MockClient((_) async => Response('', ++calls == 1 ? 503 : 204)),
    );
    await client.put(url);
    expect(calls, 2);
    calls = 0;
    await expectLater(client.post(url), throwsA(isA<ProblemException>()));
    expect(calls, 1);
  });

  test('an error answer is a problem, with or without problem+json', () async {
    AppHttpClient failing(String body, String type) => AppHttpClient(
      language: () => 'es',
      inner: MockClient((_) async => Response(body, 409, headers: {'content-type': type})),
    );
    Matcher problem(String type, String? traceId) => throwsA(
      isA<ProblemException>()
          .having((error) => error.status, 'status', 409)
          .having((error) => error.type, 'type', type)
          .having((error) => error.traceId, 'traceId', traceId),
    );
    await expectLater(
      failing('{"type": "t", "traceId": "a", "title": 3}', 'application/problem+json').get(url),
      problem('t', 'a'),
    );
    await expectLater(failing('<html>', 'text/html').get(url), problem('about:blank', null));
  });
}
