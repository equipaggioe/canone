import 'dart:typed_data';

import 'package:http/http.dart' show MultipartFile;

import '../../domain/models/call_standing.dart';
import '../services/api/api.dart';

/// The video calls of the person of the session.
abstract class CallRepository {
  /// The call that did not end, and whether somebody attends [reason].
  Future<CallStanding> fetch(CallReason reason);

  /// Starts the call [id], if it did not exist, and returns what opens its room. Each time, the
  /// key of before stops working.
  Future<VideoCallEntry> enter(String id, VideoCallPut call);

  /// Sends the photo that the operator asked for.
  Future<void> sendPhoto(String id, String photo, Uint8List bytes);

  /// Hangs up, for both.
  Future<void> end(String id);
}

/// A [CallRepository] in the server.
///
/// The `http.Client` of the app throws every answer that is not 2xx (flutter.md, «Errores»), so
/// any other one here is a programming error.
class RemoteCallRepository implements CallRepository {
  RemoteCallRepository(this._api);

  final VideoCallsClient _api;

  @override
  Future<CallStanding> fetch(CallReason reason) async {
    // Not the wait of a record: it wraps what failed in an Error, which no screen explains.
    final answers = await Future.wait<Object>([
      _api.videoCallsCurrent(),
      _api.videoCallsAvailability(reason: reason),
    ]);
    return switch (answers) {
      [VideoCallsCurrent200(value: final own), VideoCallsAvailability200(:final value)] =>
        CallStanding(current: own.videoCall, isAttended: value.available),
      _ => throw StateError('Unexpected answer: $answers'),
    };
  }

  @override
  Future<VideoCallEntry> enter(String id, VideoCallPut call) async {
    final started = await _api.videoCallsPut(callId: id, body: call);
    if (started is! VideoCallsPut200 && started is! VideoCallsPut201) {
      throw StateError('Unexpected answer: $started');
    }
    return switch (await _api.videoCallsEnter(callId: id)) {
      VideoCallsEnter200(:final value) => value,
      final other => throw StateError('Unexpected answer: $other'),
    };
  }

  @override
  Future<void> sendPhoto(String id, String photo, Uint8List bytes) async {
    final answer = await _api.videoCallsAnswer(
      callId: id,
      photo: photo,
      file: MultipartFile.fromBytes('file', bytes, filename: 'photo.jpg'),
    );
    if (answer is! VideoCallsAnswer204) {
      throw StateError('Unexpected answer: $answer');
    }
  }

  @override
  Future<void> end(String id) async {
    final answer = await _api.videoCallsEnd(callId: id);
    if (answer is! VideoCallsEnd204) {
      throw StateError('Unexpected answer: $answer');
    }
  }
}
