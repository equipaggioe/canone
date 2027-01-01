import 'dart:async';
import 'dart:io';
import 'dart:math';

import 'package:flutter/widgets.dart';

import '../../data/services/api/api.dart';
import '../../data/services/room_service.dart';
import '../../data/services/rtc_service.dart';
import '../../domain/models/room_signal.dart';

/// How a call is.
enum CallStatus {
  /// It asks for the camera and the microphone.
  opening,

  /// The person did not let the app use them.
  denied,

  /// They do not open for anything else.
  broken,

  /// In the room, and the operator is not.
  waiting,
  connecting,
  connected,

  /// It was connected, and looks for the way back.
  reconnecting,

  /// Somebody hung up, or the time of the room ended.
  ended,

  /// The person went on in another device.
  elsewhere,

  /// The server does not let the person in, or something broke.
  failed;

  /// Whether the call ended for this device: to come back, the screen starts another one.
  bool get isOver => this == ended || this == elsewhere || this == failed;
}

/// The side of the person in a video call: its camera and its microphone, its room in Equipaggio,
/// and the way to the operator, which it looks for again after each cut (flutter.md,
/// «Videollamada»). It is `VideoCall` of sveltekit.md, for the person.
///
/// The operator makes the offers of a new connection, and if two cross, its own stands.
class VideoCallController extends ChangeNotifier with WidgetsBindingObserver {
  VideoCallController(this._rtc, this._rooms, {required this._enter, required this._onChange});

  final RtcService _rtc;
  final RoomService _rooms;

  /// Asks the server of the product for the key of the person.
  final Future<VideoCallEntry> Function() _enter;

  /// What the server keeps of the call may have changed: the operator told it, or came back.
  final void Function() _onChange;

  /// How long a cut is left alone: most of them heal.
  static const _healTime = Duration(seconds: 2);

  /// How long the room has to answer: nothing tells at once that the network changed.
  static const _answerTime = Duration(seconds: 4);

  /// The first and the longest wait to come back to the room.
  static const _firstWait = Duration(milliseconds: 500);
  static const _longestWait = Duration(seconds: 5);

  // How the room says why it closed: 4001, the same key came in from somewhere else; 4401, the key
  // does not work; 1003 and 1008, the app sent what the room does not take.
  static const _elsewhere = 4001;
  static const _unknown = 4401;
  static const _refused = {WebSocketStatus.unsupportedData, WebSocketStatus.policyViolation};

  final _random = Random();

  CallStatus _status = CallStatus.opening;
  CallCamera? _camera;
  CallMicrophone? _microphone;
  CallPicture? _remote;
  bool _isMuted = false;
  bool _isDark = false;

  VideoCallEntry? _entry;
  RoomLink? _link;
  _Way? _way;
  int _meetings = 0;
  IceServers _servers = const [];
  bool _isRelayOnly = false;
  bool _wasConnected = false;
  int _attempt = 0;

  /// Whether the room refused the last key, before it let the person in.
  bool _isRefused = false;

  /// Whether the camera of the call is off for a photo.
  bool _isReleased = false;

  /// The camera of the photo, which goes in place of the one of the call.
  CallCamera? _lent;

  /// Whether the app is not on screen.
  bool _isAway = false;
  bool _isDisposed = false;

  /// One signal is applied after another, and so are the changes of the camera.
  Future<void> _last = Future.value();
  Future<void> _lastCamera = Future.value();
  Timer? _heal;
  Timer? _answer;
  Timer? _back;

  CallStatus get status => _status;

  /// What the person sends; null while its camera is off.
  CallPicture? get local => _isDark || _isReleased ? null : _camera;

  /// What the operator sends.
  CallPicture? get remote => _remote;

  /// Whether the microphone is on, and with it the call.
  bool get isOpen => _microphone != null;

  bool get isMuted => _isMuted;

  /// Whether the person turned its camera off.
  bool get isDark => _isDark;

  /// Opens the camera and the microphone, and enters the room. Again after they did not open, it
  /// asks for them again. It throws what the server answered, if it does not let the person in.
  Future<void> start() async {
    _move(CallStatus.opening);
    try {
      final (camera, microphone) = await _rtc.openMedia();
      if (_status.isOver) {
        await (camera.close(), microphone.close()).wait;
        return;
      }
      _camera = camera;
      _microphone = microphone;
    } on RtcException catch (error) {
      _move(error.isDenied ? CallStatus.denied : CallStatus.broken);
      return;
    }
    WidgetsBinding.instance.addObserver(this);
    try {
      await _rtc.beginConversation();
    } on RtcException catch (error) {
      // It is heard all the same, where the system chooses.
      debugPrint('The sound stays where it was: $error');
    }
    if (!_status.isOver) {
      _move(CallStatus.waiting);
      await _admit();
    }
  }

  /// Leaves the room and turns the camera off. To hang up for both, the server ends the call.
  void close() => _finish(CallStatus.ended);

  @override
  void dispose() {
    _isDisposed = true;
    _finish(CallStatus.ended);
    super.dispose();
  }

  /// Silences the microphone, or not.
  void mute({required bool isMuted}) {
    _isMuted = isMuted;
    _microphone?.mute(isMuted: isMuted);
    _notify();
  }

  /// Turns the picture of the person off, or on.
  void darken({required bool isDark}) {
    _isDark = isDark;
    if (!isDark && _camera == null && !_isReleased) {
      unawaited(_openCamera());
    }
    _camera?.darken(isDark: isDark);
    _notify();
  }

  /// Opens the camera of a photo in place of the one of the call, and the operator sees it. A phone
  /// opens one at a time, so the one of the call stays off until [reclaim].
  Future<CallCamera> lend({required bool isFront}) async {
    _isReleased = true;
    _notify();
    await _closeCamera();
    final camera = await _rtc.openCamera(isFront: isFront, isForPhoto: true);
    _lent = camera;
    await _way?.connection.show(camera);
    return camera;
  }

  /// Turns the camera of a photo off. The call goes on with its sound.
  Future<void> giveBack(CallCamera camera) async {
    if (_lent == camera) {
      _lent = null;
      await _way?.connection.show(null);
    }
    await camera.close();
  }

  /// Opens the camera of the call again, after a photo.
  Future<void> reclaim() async {
    _isReleased = false;
    if (!_status.isOver) {
      await _openCamera();
    }
  }

  /// Tells the operator that the server has something new about the call, as after a photo.
  Future<void> notifyPeer() async => _way?.connection.sendNote();

  // The person has to be looking: its video stops while the app is not on screen, and the system
  // takes its camera away.
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.hidden && !_isAway) {
      _isAway = true;
      unawaited(_closeCamera(isBlackBefore: true));
    } else if (state == AppLifecycleState.resumed && _isAway) {
      _isAway = false;
      if (!_isReleased) {
        unawaited(_openCamera());
      }
      // The system may have stopped the timers.
      if (_back != null) {
        unawaited(_open());
      }
    }
  }

  /// Opens the camera of the call. If the device does not give it, the picture of the person stays
  /// off, and to turn it on tries again.
  Future<void> _openCamera() => _lastCamera = _lastCamera.then((_) async {
    if (_camera != null || _isReleased || _isAway || _status.isOver) {
      return;
    }
    try {
      final camera = await _rtc.openCamera(isFront: true);
      if (_isReleased || _isAway || _status.isOver) {
        return await camera.close();
      }
      _camera = camera..darken(isDark: _isDark);
      await _way?.connection.show(camera);
    } on RtcException catch (error) {
      debugPrint('The camera did not open again: $error');
      _isDark = true;
    }
    _notify();
  });

  /// How long the operator takes to get black instead of the last picture of a camera.
  static const _blackTime = Duration(milliseconds: 300);

  /// Turns the camera of the call off. With [isBlackBefore], the operator sees black: otherwise it
  /// keeps the last picture, as if the person were still there.
  Future<void> _closeCamera({bool isBlackBefore = false}) =>
      _lastCamera = _lastCamera.then((_) async {
        final camera = _camera;
        if (camera == null) {
          return;
        }
        _camera = null;
        _notify();
        if (isBlackBefore) {
          camera.darken(isDark: true);
          await Future<void>.delayed(_blackTime);
        }
        await _way?.connection.show(null);
        await camera.close();
      });

  /// Asks for a key, and enters with it.
  Future<void> _admit() async {
    try {
      _entry = await _enter();
    } on Exception {
      _finish(CallStatus.failed);
      rethrow;
    }
    await _open();
  }

  Future<void> _open() async {
    _back?.cancel();
    _back = null;
    final entry = _entry;
    if (_status.isOver || entry == null) {
      return;
    }
    final RoomLink link;
    try {
      link = await _rooms.enter(entry);
    } on IOException {
      _drop(null);
      return;
    }
    if (_status.isOver) {
      link.close();
      return;
    }
    _link = link;
    link.messages.listen(
      (text) {
        final signal = link == _link ? RoomSignal.parse(text) : null;
        if (signal != null) {
          _take(signal);
        }
      },
      onDone: () {
        if (link == _link) {
          _drop(link.closeCode);
        }
      },
      // The end of the connection comes after it, and says the same.
      onError: (Object error) => debugPrint('The room failed: $error'),
    );
  }

  /// Comes back to the room, or ends.
  void _drop(int? code) {
    _link = null;
    _answer?.cancel();
    _answer = null;
    switch (code) {
      case WebSocketStatus.normalClosure:
        _finish(CallStatus.ended);
      case _elsewhere:
        _finish(CallStatus.elsewhere);
      case _ when _refused.contains(code):
        _finish(CallStatus.failed);
      // A new key, once: a room that refuses that one too refuses them all.
      case _unknown when _isRefused:
        _finish(CallStatus.failed);
      case _unknown:
        _isRefused = true;
        unawaited(_admit().onError<Exception>((_, _) {}));
      case _:
        final wait = _firstWait * pow(2, min(_attempt++, 10));
        final shortened =
            (wait < _longestWait ? wait : _longestWait) * (0.5 + _random.nextDouble() / 2);
        _back = Timer(shortened, () => unawaited(_open()));
    }
  }

  void _take(RoomSignal signal) {
    switch (signal) {
      case RoomReady(:final hasPeer, :final isRelayOnly, :final servers):
        _attempt = 0;
        _isRefused = false;
        _servers = servers;
        _isRelayOnly = isRelayOnly;
        if (hasPeer) {
          _meet();
        }
      case PeerJoined():
        _meet();
      case PeerLeft():
        _part();
        _move(CallStatus.waiting);
      case ServersRenewed(:final servers):
        _answer?.cancel();
        _answer = null;
        _servers = servers;
        _queue(_offerAgain);
      case OfferReceived(:final sdp):
        _queue((way) => _accept(way, sdp));
      case AnswerReceived(:final sdp):
        _queue((way) async {
          if (way.isOffering) {
            await way.connection.accept(sdp);
            way.isOffering = false;
            await way.describe();
          }
        });
      case PathReceived(:final path):
        _queue((way) => way.add(path));
    }
  }

  /// Applies a signal after the ones before it. One of a connection that another replaced is left
  /// out; one that fails looks for the way again.
  void _queue(Future<void> Function(_Way way) work) {
    final meeting = _meetings;
    _last = _last.then((_) async {
      // Read here: the connection may have been opening.
      final way = _way;
      if (way == null || meeting != _meetings) {
        return;
      }
      try {
        await work(way);
      } on RtcException catch (error) {
        if (way == _way) {
          debugPrint('A signal of the call failed: $error');
          _restart();
        }
      }
    });
  }

  /// Starts a connection from nothing, each time the two are in the room: a side cannot know
  /// whether the other kept its own.
  void _meet() {
    _part();
    _move(_wasConnected ? CallStatus.reconnecting : CallStatus.connecting);
    final meeting = _meetings;
    _last = _last.then((_) async {
      final microphone = _microphone;
      if (microphone == null || meeting != _meetings) {
        return;
      }
      try {
        final shown = _lent ?? _camera;
        final connection = await _rtc.connect(
          servers: _servers,
          isRelayOnly: _isRelayOnly,
          microphone: microphone,
          camera: shown,
        );
        if (meeting != _meetings) {
          return await connection.close();
        }
        final way = _way = _Way(connection);
        way.events = connection.events.listen((event) => _hear(way, event));
        // The camera may have changed meanwhile.
        if ((_lent ?? _camera) != shown) {
          await connection.show(_lent ?? _camera);
        }
      } on RtcException catch (error) {
        debugPrint('WebRTC did not start: $error');
        _finish(CallStatus.failed);
      }
    });
  }

  /// Forgets the connection with the operator.
  void _part() {
    _heal?.cancel();
    _answer?.cancel();
    _heal = _answer = null;
    _meetings++;
    final way = _way;
    _way = null;
    _remote = null;
    unawaited(way?.close());
  }

  void _hear(_Way way, RtcEvent event) {
    if (way != _way) {
      return;
    }
    switch (event) {
      case PathFound(:final path):
        _link?.send(RoomMessage.path(path));
      case PictureArrived(:final picture):
        _remote = picture;
        _notify();
      case NoteArrived():
        _onChange();
      case ConnectionChanged(change: ConnectionChange.connected):
        _heal?.cancel();
        _heal = null;
        _wasConnected = true;
        _move(CallStatus.connected);
        _onChange();
      case ConnectionChanged(change: ConnectionChange.cut):
        _move(CallStatus.reconnecting);
        _heal?.cancel();
        _heal = Timer(_healTime, _restart);
      case ConnectionChanged(change: ConnectionChange.failed):
        _move(_wasConnected ? CallStatus.reconnecting : CallStatus.connecting);
        _restart();
    }
  }

  /// Looks for another path, with new servers: coturn refuses a credential that expired. A room
  /// that does not answer is a dead connection, which nothing else told yet.
  void _restart() {
    _heal?.cancel();
    _heal = null;
    final link = _link;
    // Without a room, the next one starts from nothing.
    if (_answer != null || link == null) {
      return;
    }
    link.send(RoomMessage.servers);
    _answer = Timer(_answerTime, () {
      _answer = null;
      _link = null;
      link.close();
      unawaited(_open());
    });
  }

  Future<void> _offerAgain(_Way way) async {
    await way.connection.setServers(_servers, isRelayOnly: _isRelayOnly);
    if (!way.isOffering) {
      way.isOffering = true;
      _tell(way, RoomMessage.offer(await way.connection.offerAgain()));
    }
  }

  Future<void> _accept(_Way way, String offer) async {
    if (way.isOffering) {
      // transversal.md: the person leaves its own offer, and the operator does not.
      await way.connection.rollBack();
      way.isOffering = false;
    }
    final answer = await way.connection.answer(offer);
    await way.describe();
    _tell(way, RoomMessage.answer(answer));
  }

  /// Sends what [way] says of itself, unless another one took its place.
  void _tell(_Way way, String message) {
    if (way == _way) {
      _link?.send(message);
    }
  }

  void _finish(CallStatus status) {
    if (_status.isOver) {
      return;
    }
    WidgetsBinding.instance.removeObserver(this);
    _back?.cancel();
    _back = null;
    _part();
    final (link, camera, microphone) = (_link, _camera, _microphone);
    _link = null;
    _camera = null;
    _microphone = null;
    link?.close();
    _move(status);
    unawaited(_turnOff(camera, microphone));
  }

  Future<void> _turnOff(CallCamera? camera, CallMicrophone? microphone) async {
    await camera?.close();
    if (microphone != null) {
      await microphone.close();
      await _rtc.endConversation();
    }
  }

  void _move(CallStatus status) {
    _status = status;
    _notify();
  }

  void _notify() {
    if (!_isDisposed) {
      notifyListeners();
    }
  }
}

/// The connection with the operator, from one meeting in the room to the next.
class _Way {
  _Way(this.connection);

  final RtcConnection connection;
  late final StreamSubscription<RtcEvent> events;

  /// Whether an offer of this side waits for its answer.
  bool isOffering = false;

  /// Whether the operator described itself: until then, its paths wait.
  bool _isDescribed = false;
  final _early = <NetworkPath>[];

  Future<void> add(NetworkPath path) async {
    if (_isDescribed) {
      await connection.addPath(path);
    } else {
      _early.add(path);
    }
  }

  /// The operator described itself: its paths go in.
  Future<void> describe() async {
    _isDescribed = true;
    for (final path in _early) {
      await connection.addPath(path);
    }
    _early.clear();
  }

  Future<void> close() {
    unawaited(events.cancel());
    return connection.close();
  }
}
