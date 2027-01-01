import 'dart:convert';

/// What a room of Equipaggio sends to the app, by its WebSocket (flutter.md, «Videollamada»).
sealed class RoomSignal {
  const RoomSignal();

  /// Reads a message of the room. One of a type that the app does not know is null.
  static RoomSignal? parse(String text) {
    final message = jsonDecode(text) as Map<String, Object?>;
    final data = message['data'] as Map<String, Object?>? ?? const {};
    return switch (message['type']) {
      'ready' => RoomReady(
        hasPeer: data['peer']! as bool,
        isRelayOnly: data['relayOnly']! as bool,
        servers: _servers(data),
      ),
      'peer_joined' => const PeerJoined(),
      'peer_left' => const PeerLeft(),
      'ice_servers' => ServersRenewed(_servers(data)),
      'description' when data['type'] == 'offer' => OfferReceived(data['sdp']! as String),
      'description' => AnswerReceived(data['sdp']! as String),
      'candidate' => PathReceived(
        NetworkPath(
          data['candidate']! as String,
          mid: data['sdpMid'] as String?,
          line: data['sdpMLineIndex'] as int?,
        ),
      ),
      _ => null,
    };
  }

  static IceServers _servers(Map<String, Object?> data) => [
    for (final server in data['iceServers']! as List<Object?>) server! as Map<String, Object?>,
  ];
}

/// The servers that help the two sides find a path, as WebRTC takes them.
typedef IceServers = List<Map<String, Object?>>;

/// The app is in the room.
final class RoomReady extends RoomSignal {
  const RoomReady({required this.hasPeer, required this.isRelayOnly, required this.servers});

  /// Whether the operator is there too.
  final bool hasPeer;

  /// Whether the video only goes through the server, so no side knows the address of the other.
  final bool isRelayOnly;
  final IceServers servers;
}

/// The operator came in, or back.
final class PeerJoined extends RoomSignal {
  const PeerJoined();
}

/// The operator left.
final class PeerLeft extends RoomSignal {
  const PeerLeft();
}

/// The servers that the app asked for, with another credential.
final class ServersRenewed extends RoomSignal {
  const ServersRenewed(this.servers);

  final IceServers servers;
}

/// What the operator offers.
final class OfferReceived extends RoomSignal {
  const OfferReceived(this.sdp);

  final String sdp;
}

/// What the operator answers to an offer of the app.
final class AnswerReceived extends RoomSignal {
  const AnswerReceived(this.sdp);

  final String sdp;
}

/// A path to the operator.
final class PathReceived extends RoomSignal {
  const PathReceived(this.path);

  final NetworkPath path;
}

/// A path to one of the sides.
final class NetworkPath {
  const NetworkPath(this.candidate, {this.mid, this.line});

  final String candidate;
  final String? mid;
  final int? line;
}

/// What the app sends to its room, already written.
abstract final class RoomMessage {
  static final servers = jsonEncode({'type': 'ice_servers'});

  static String offer(String sdp) => _description('offer', sdp);

  static String answer(String sdp) => _description('answer', sdp);

  static String path(NetworkPath path) => jsonEncode({
    'type': 'candidate',
    'data': {
      'candidate': path.candidate,
      'sdpMid': path.mid,
      'sdpMLineIndex': path.line,
      'usernameFragment': null,
    },
  });

  static String _description(String type, String sdp) => jsonEncode({
    'type': 'description',
    'data': {'type': type, 'sdp': sdp},
  });
}
