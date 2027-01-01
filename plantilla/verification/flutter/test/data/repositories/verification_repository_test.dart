import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart';
import 'package:http/testing.dart';
import 'package:PIEZA/data/repositories/verification_repository.dart';
import 'package:PIEZA/data/services/api/api.dart';

import '../../verification_fakes.dart';

void main() {
  late List<Request> requests;

  RemoteVerificationRepository answering(Object? Function(Request request) answer) {
    requests = [];
    final client = MockClient((request) async {
      requests.add(request);
      final body = answer(request);
      return body == null
          ? Response('', 204)
          : Response(jsonEncode(body), 200, headers: {'content-type': 'application/json'});
    });
    return RemoteVerificationRepository(
      VerificationsClient(client, baseUrl: Uri.parse('https://sample.example')),
    );
  }

  test('what the product takes and what the person sent come together', () async {
    final latest = verification(missing: [IdentityPhoto.face]);
    final repository = answering(
      (request) => request.url.path == '/api/verification-documents'
          ? [for (final country in countries) country.toJson()]
          : {'latest': latest.toJson(), 'approved': null},
    );
    final read = await repository.fetch();
    expect(read.open, latest);
    expect(read.approved, isNull);
    expect(read.photosOf(latest), hasLength(3));
  });

  test('without a network it throws what the screen explains', () async {
    final repository = answering((_) => throw ClientException('no network'));
    await expectLater(repository.fetch(), throwsA(isA<ClientException>()));
  });

  test('it starts with the document and the consent', () async {
    final repository = answering((_) => verification().toJson());
    const document = VerificationPut(
      country: 'MX',
      document: IdentityDocument.passport,
      notice: '2026-12',
      consent: true,
    );
    await repository.start('an-id', document);
    expect(requests.single.method, 'PUT');
    expect(requests.single.url.path, '/api/verifications/an-id');
    expect(jsonDecode(requests.single.body), document.toJson());
  });

  test('a photo goes as a file, and then the verification is sent', () async {
    final repository = answering((_) => null);
    await repository.sendPhoto('an-id', IdentityPhoto.idFront, Uint8List.fromList([1, 2, 3]));
    await repository.submit('an-id');
    final [photo, submission] = requests;
    expect(photo.url.path, '/api/verifications/an-id/photos/id_front');
    expect(photo.headers['content-type'], startsWith('multipart/form-data'));
    expect(latin1.decode(photo.bodyBytes), contains('name="file"; filename="photo.jpg"'));
    expect(submission.url.path, '/api/verifications/an-id/submission');
  });
}
