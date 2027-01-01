import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart';
import 'package:http/testing.dart';
import 'package:PIEZA/data/repositories/call_repository.dart';
import 'package:PIEZA/data/services/api/api.dart';

import '../../call_fakes.dart';

void main() {
  late List<Request> requests;

  RemoteCallRepository answering(Object? Function(Request request) answer) {
    requests = [];
    final client = MockClient((request) async {
      requests.add(request);
      final body = answer(request);
      return body == null
          ? Response('', 204)
          : Response(jsonEncode(body), 200, headers: {'content-type': 'application/json'});
    });
    return RemoteCallRepository(
      VideoCallsClient(client, baseUrl: Uri.parse('https://sample.example')),
    );
  }

  test('the open call and who attends come together', () async {
    final open = videoCall(asked: 'id_back');
    final repository = answering(
      (request) => request.url.path.endsWith('current')
          ? {'videoCall': open.toJson()}
          : {'available': request.url.queryParameters['reason'] == 'verification'},
    );
    final standing = await repository.fetch(CallReason.verification);
    expect((standing.current, standing.isAttended), (open, true));
  });

  test('without a network it throws what the screen explains', () async {
    final repository = answering((_) => throw ClientException('no network'));
    await expectLater(repository.fetch(CallReason.verification), throwsA(isA<ClientException>()));
  });

  test('it starts the call and then asks for the key', () async {
    final repository = answering(
      (request) => request.method == 'PUT' ? videoCall().toJson() : entry.toJson(),
    );
    const call = VideoCallPut(reason: CallReason.verification, subjectId: 'a-subject');
    expect(await repository.enter('a-call', call), entry);
    final [start, key] = requests;
    expect((start.method, start.url.path), ('PUT', '/api/video-calls/a-call'));
    expect(jsonDecode(start.body), call.toJson());
    expect((key.method, key.url.path), ('POST', '/api/video-calls/a-call/key'));
  });

  test('the photo goes as a file, and either side hangs up', () async {
    final repository = answering((_) => null);
    await repository.sendPhoto('a-call', 'id_back', Uint8List.fromList([1, 2, 3]));
    await repository.end('a-call');
    final [photo, end] = requests;
    expect(photo.url.path, '/api/video-calls/a-call/photos/id_back');
    expect(photo.headers['content-type'], startsWith('multipart/form-data'));
    expect((end.method, end.url.path), ('POST', '/api/video-calls/a-call/end'));
  });
}
