import 'dart:async';
import 'dart:io';

import 'api/api.dart';

/// The connection of the app with its room.
abstract interface class RoomLink {
  /// What the room sends. It ends when the connection does, and then [closeCode] says why.
  Stream<String> get messages;

  int? get closeCode;

  void send(String message);

  /// Leaves the room: the operator sees it at once.
  void close();
}

/// The rooms of Equipaggio, where the two sides of a call meet.
abstract interface class RoomService {
  /// Enters a room. Throws an [IOException] if the network does not let it.
  Future<RoomLink> enter(VideoCallEntry entry);
}

/// The [RoomService] of dart:io.
final class RemoteRoomService implements RoomService {
  const RemoteRoomService();

  static const _protocol = 'video-room';

  /// Without an answer to one of these, the connection is dead: nothing else tells it.
  static const _ping = Duration(seconds: 10);

  @override
  Future<RoomLink> enter(VideoCallEntry entry) async {
    final socket = await WebSocket.connect(entry.url, protocols: [_protocol, entry.key]);
    return _RemoteLink(socket..pingInterval = _ping);
  }
}

final class _RemoteLink implements RoomLink {
  _RemoteLink(this._socket);

  final WebSocket _socket;

  @override
  Stream<String> get messages => _socket.where((message) => message is String).cast();

  @override
  int? get closeCode => _socket.closeCode;

  @override
  void send(String message) => _socket.add(message);

  // 1000 frees the place at once; without it, the room waits for this side to come back.
  @override
  void close() => unawaited(_socket.close(WebSocketStatus.normalClosure));
}
