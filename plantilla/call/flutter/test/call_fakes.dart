import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/widgets.dart';
import 'package:PIEZA/data/repositories/call_repository.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/data/services/problem.dart';
import 'package:PIEZA/data/services/room_service.dart';
import 'package:PIEZA/data/services/rtc_service.dart';
import 'package:PIEZA/domain/models/call_standing.dart';
import 'package:PIEZA/domain/models/room_signal.dart';

const entry = VideoCallEntry(url: 'wss://room.example', key: 'the-key');

/// A call about a verification.
OwnVideoCall videoCall({String id = '5d1f0c52-7c0e-4f0a-a2a7-3a1d1f0e9b07', String? asked}) =>
    OwnVideoCall(
      id: id,
      reason: CallReason.verification,
      subjectId: '0b0e6f4e-5a43-4c3b-9d2e-6f1f6f2b1a01',
      status: VideoCallStatus.waiting,
      createdAt: DateTime.utc(2026, 12, 30),
      startedAt: null,
      endedAt: null,
      asked: asked,
    );

/// A [CallRepository] in memory, which answers as the server.
class FakeCallRepository implements CallRepository {
  FakeCallRepository({this.current, this.isAttended = true});

  OwnVideoCall? current;
  bool isAttended;

  /// What the next call throws.
  Exception? failure;
  final List<(String, VideoCallPut)> entered = [];
  final List<(String, String)> sent = [];
  final List<String> ended = [];

  @override
  Future<CallStanding> fetch(CallReason reason) async {
    _check();
    return CallStanding(current: current, isAttended: isAttended);
  }

  @override
  Future<VideoCallEntry> enter(String id, VideoCallPut call) async {
    _check();
    entered.add((id, call));
    if (current == null && !isAttended) {
      throw ProblemException(409, const {});
    }
    current ??= videoCall(id: id);
    return entry;
  }

  @override
  Future<void> sendPhoto(String id, String photo, Uint8List bytes) async {
    _check();
    sent.add((id, photo));
    current = videoCall(id: id);
  }

  @override
  Future<void> end(String id) async {
    _check();
    ended.add(id);
    current = null;
  }

  void _check() {
    if (failure case final thrown?) {
      failure = null;
      throw thrown;
    }
  }
}

/// A [RoomService] whose rooms the test moves.
class FakeRoomService implements RoomService {
  final List<FakeRoomLink> links = [];

  /// What the next entry throws.
  Exception? failure;

  FakeRoomLink get link => links.last;

  @override
  Future<RoomLink> enter(VideoCallEntry entry) async {
    if (failure case final thrown?) {
      failure = null;
      throw thrown;
    }
    final link = FakeRoomLink(entry);
    links.add(link);
    return link;
  }
}

class FakeRoomLink implements RoomLink {
  FakeRoomLink(this.entry);

  final VideoCallEntry entry;
  final _messages = StreamController<String>();
  final List<String> sent = [];
  bool isClosed = false;

  @override
  int? closeCode;

  @override
  Stream<String> get messages => _messages.stream;

  @override
  void send(String message) => sent.add(message);

  @override
  void close() => isClosed = true;

  void say(String message) => _messages.add(message);

  /// The person is in, with the operator or not.
  void ready({bool hasPeer = false, bool isRelayOnly = false}) => say(
    '{"type": "ready", "data": {"side": "guest", "peer": $hasPeer, "relayOnly": $isRelayOnly, '
    '"iceServers": [{"urls": ["turn:turn.example"]}]}}',
  );

  /// The connection ends with [code], or is cut without one.
  void drop([int? code]) {
    closeCode = code;
    unawaited(_messages.close());
  }
}

/// A [RtcService] without cameras nor network.
class FakeRtcService implements RtcService {
  /// What the next camera or microphone throws.
  RtcException? failure;
  final List<FakeCallCamera> cameras = [];
  final List<FakeCallMicrophone> microphones = [];
  final List<FakeConnection> connections = [];
  bool isConversing = false;

  /// The photo that its cameras take.
  Uint8List photo = Uint8List(0);

  FakeCallCamera get camera => cameras.last;
  FakeConnection get connection => connections.last;

  @override
  Future<(CallCamera, CallMicrophone)> openMedia() async {
    final camera = await openCamera(isFront: true);
    microphones.add(FakeCallMicrophone());
    return (camera, microphones.last);
  }

  @override
  Future<FakeCallCamera> openCamera({required bool isFront, bool isForPhoto = false}) async {
    if (failure case final thrown?) {
      failure = null;
      throw thrown;
    }
    assert(cameras.every((camera) => camera.isClosed), 'A phone opens one at a time');
    cameras.add(FakeCallCamera(photo, isFront: isFront, isForPhoto: isForPhoto));
    return cameras.last;
  }

  @override
  Future<RtcConnection> connect({
    required IceServers servers,
    required bool isRelayOnly,
    required CallMicrophone microphone,
    required CallCamera? camera,
  }) async {
    connections.add(FakeConnection(servers, isRelayOnly: isRelayOnly, shown: camera));
    return connections.last;
  }

  @override
  Future<void> beginConversation() async => isConversing = true;

  @override
  Future<void> endConversation() async => isConversing = false;
}

class FakePicture implements CallPicture {
  const FakePicture();

  @override
  Widget view({bool isMirrored = false, bool isFilled = false}) => const SizedBox.expand();
}

class FakeCallCamera extends FakePicture implements CallCamera {
  FakeCallCamera(this._photo, {required this.isFront, required this.isForPhoto});

  final Uint8List _photo;
  final bool isFront;
  final bool isForPhoto;
  bool isDark = false;
  bool isClosed = false;

  @override
  Widget get preview => const AspectRatio(aspectRatio: 9 / 16);

  @override
  void darken({required bool isDark}) => this.isDark = isDark;

  @override
  Future<Uint8List> takePhoto() async => _photo;

  @override
  Future<void> close() async => isClosed = true;
}

class FakeCallMicrophone implements CallMicrophone {
  bool isMuted = false;
  bool isClosed = false;

  @override
  void mute({required bool isMuted}) => this.isMuted = isMuted;

  @override
  Future<void> close() async => isClosed = true;
}

/// A connection that says what it was told, and no network.
class FakeConnection implements RtcConnection {
  FakeConnection(this.servers, {required this.isRelayOnly, required this.shown});

  final _events = StreamController<RtcEvent>();
  IceServers servers;
  bool isRelayOnly;
  CallCamera? shown;
  bool isClosed = false;

  /// What it was told, in its order.
  final List<String> told = [];

  void tell(RtcEvent event) => _events.add(event);

  void move(ConnectionChange change) => tell(ConnectionChanged(change));

  @override
  Stream<RtcEvent> get events => _events.stream;

  @override
  Future<String> offerAgain() async {
    told.add('offer');
    return 'my offer';
  }

  @override
  Future<void> rollBack() async => told.add('roll back');

  @override
  Future<String> answer(String offer) async {
    if (offer == 'broken') {
      throw const RtcException('broken');
    }
    told.add('answer $offer');
    return 'my answer';
  }

  @override
  Future<void> accept(String answer) async => told.add('accept $answer');

  @override
  Future<void> addPath(NetworkPath path) async => told.add('path ${path.candidate}');

  @override
  Future<void> setServers(IceServers servers, {required bool isRelayOnly}) async {
    this.servers = servers;
    this.isRelayOnly = isRelayOnly;
  }

  @override
  Future<void> show(CallCamera? camera) async => shown = camera;

  @override
  Future<void> sendNote() async => told.add('note');

  @override
  Future<void> close() async => isClosed = true;
}
