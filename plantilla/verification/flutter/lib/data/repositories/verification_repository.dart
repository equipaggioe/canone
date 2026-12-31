import 'dart:typed_data';

import 'package:http/http.dart' show MultipartFile;

import '../../domain/models/verifications.dart';
import '../services/api/api.dart';

/// The verifications of the person of the session.
abstract class VerificationRepository {
  Future<Verifications> fetch();

  /// Starts the verification [id], or changes the document of one not sent.
  Future<void> start(String id, VerificationPut document);

  /// Sends a photo, in place of the previous one.
  Future<void> sendPhoto(String id, IdentityPhoto photo, Uint8List bytes);

  /// Sends the verification to whoever decides.
  Future<void> submit(String id);
}

/// A [VerificationRepository] in the server.
///
/// The `http.Client` of the app throws every answer that is not 2xx (flutter.md, «Errores»), so
/// any other one here is a programming error.
class RemoteVerificationRepository implements VerificationRepository {
  RemoteVerificationRepository(this._api);

  final VerificationsClient _api;

  @override
  Future<Verifications> fetch() async {
    final (documents, current) = await (
      _api.verificationsDocuments(),
      _api.verificationsCurrent(),
    ).wait;
    return switch ((documents, current)) {
      (VerificationsDocuments200(value: final countries), VerificationsCurrent200(:final value)) =>
        Verifications(countries: countries, latest: value.latest, approved: value.approved),
      _ => throw StateError('Unexpected answer: $documents, $current'),
    };
  }

  @override
  Future<void> start(String id, VerificationPut document) async {
    final answer = await _api.verificationsPut(verificationId: id, body: document);
    if (answer is! VerificationsPut200 && answer is! VerificationsPut201) {
      throw StateError('Unexpected answer: $answer');
    }
  }

  @override
  Future<void> sendPhoto(String id, IdentityPhoto photo, Uint8List bytes) async {
    final answer = await _api.verificationsAddPhoto(
      verificationId: id,
      photo: photo,
      file: MultipartFile.fromBytes('file', bytes, filename: 'photo.jpg'),
    );
    if (answer is! VerificationsAddPhoto204) {
      throw StateError('Unexpected answer: $answer');
    }
  }

  @override
  Future<void> submit(String id) async {
    final answer = await _api.verificationsSubmit(verificationId: id);
    if (answer is! VerificationsSubmit204) {
      throw StateError('Unexpected answer: $answer');
    }
  }
}
