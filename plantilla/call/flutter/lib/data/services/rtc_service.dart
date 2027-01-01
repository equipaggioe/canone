import 'dart:async';
import 'dart:io';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_webrtc/flutter_webrtc.dart';
import 'package:path_provider/path_provider.dart';
import 'package:wakelock_plus/wakelock_plus.dart';

import '../../domain/models/room_signal.dart';

/// WebRTC could not do something. Its plugin throws a `String`, which no `on Exception` catches.
final class RtcException implements Exception {
  const RtcException(this.message);

  final String message;

  /// Whether the person did not let the app use the camera or the microphone. The plugin only says
  /// it in its text, with the name of the error of the web.
  bool get isDenied => message.contains('NotAllowedError');

  @override
  String toString() => 'RtcException($message)';
}

/// The video of one of the sides.
abstract interface class CallPicture {
  /// What it shows, in the space it gets: whole, or [isFilled].
  Widget view({bool isMirrored = false, bool isFilled = false});
}

/// A camera of this device, on.
abstract interface class CallCamera implements CallPicture {
  /// What it sees, as high as its width asks.
  Widget get preview;

  /// Gives black, or what it sees.
  void darken({required bool isDark});

  /// What it sees now, upright and not mirrored, as a JPEG.
  Future<Uint8List> takePhoto();

  /// Turns it off.
  Future<void> close();
}

/// The microphone of this device, on.
abstract interface class CallMicrophone {
  /// Gives silence, or what it hears.
  void mute({required bool isMuted});

  /// Turns it off.
  Future<void> close();
}

/// How the connection with the other side is.
enum ConnectionChange {
  connected,

  /// It was cut, and may heal by itself.
  cut,

  /// It found no path.
  failed,
}

/// Something that happens with an [RtcConnection].
sealed class RtcEvent {
  const RtcEvent();
}

/// A path to this device, for the other side.
final class PathFound extends RtcEvent {
  const PathFound(this.path);

  final NetworkPath path;
}

final class ConnectionChanged extends RtcEvent {
  const ConnectionChanged(this.change);

  final ConnectionChange change;
}

/// The video of the other side; its sound comes alone.
final class PictureArrived extends RtcEvent {
  const PictureArrived(this.picture);

  final CallPicture picture;
}

/// The other side says that the server has something new about the call.
final class NoteArrived extends RtcEvent {
  const NoteArrived();
}

/// The connection with the other side. Each of its methods throws an [RtcException].
abstract interface class RtcConnection {
  Stream<RtcEvent> get events;

  /// What this side offers to look for another path, already its description.
  Future<String> offerAgain();

  /// Takes back an offer without an answer.
  Future<void> rollBack();

  /// The answer to an offer of the other side.
  Future<String> answer(String offer);

  /// Takes the answer of the other side.
  Future<void> accept(String answer);

  /// Adds a path to the other side.
  Future<void> addPath(NetworkPath path);

  /// Goes by [servers] from the next time that it looks for a path.
  Future<void> setServers(IceServers servers, {required bool isRelayOnly});

  /// Sends [camera], or nothing.
  Future<void> show(CallCamera? camera);

  /// Tells the other side that the server has something new about the call.
  Future<void> sendNote();

  Future<void> close();
}

/// WebRTC, in this device.
abstract interface class RtcService {
  /// The camera that looks at the person and the microphone, on. The first time, the system asks
  /// the person for both. Throws an [RtcException] when they do not open.
  Future<(CallCamera, CallMicrophone)> openMedia();

  /// The camera that looks at the person, or the one that looks away, for a call or [isForPhoto].
  /// A phone opens one at a time.
  Future<CallCamera> openCamera({required bool isFront, bool isForPhoto = false});

  /// A connection that sends the microphone and the camera.
  Future<RtcConnection> connect({
    required IceServers servers,
    required bool isRelayOnly,
    required CallMicrophone microphone,
    required CallCamera? camera,
  });

  /// Readies the device to talk: the sound goes to the loudspeaker, unless there is a headset, and
  /// the screen stays on.
  Future<void> beginConversation();

  Future<void> endConversation();
}

/// The [RtcService] of flutter_webrtc.
final class DeviceRtcService implements RtcService {
  const DeviceRtcService();

  // What a face needs. With mobile data WebRTC lowers it by itself.
  static const _call = {'width': 640, 'height': 480, 'frameRate': 20};
  // 4K is enough to read a document; the other side gets it at the size of a call.
  static const _photo = {'width': 3840, 'height': 2160, 'frameRate': 20};

  // Plain numbers: in Android, the plugin leaves out a size that comes as {'ideal': …}.
  static Map<String, Object> _video({required bool isFront, required bool isForPhoto}) => {
    'facingMode': isFront ? 'user' : 'environment',
    ...isForPhoto ? _photo : _call,
  };

  @override
  Future<(CallCamera, CallMicrophone)> openMedia() => _translate(() async {
    final stream = await navigator.mediaDevices.getUserMedia({
      'audio': true,
      'video': _video(isFront: true, isForPhoto: false),
    });
    return (_DeviceCamera(stream, isShared: true), _DeviceMicrophone(stream));
  });

  @override
  Future<CallCamera> openCamera({required bool isFront, bool isForPhoto = false}) => _translate(
    () async => _DeviceCamera(
      await navigator.mediaDevices.getUserMedia({
        'audio': false,
        'video': _video(isFront: isFront, isForPhoto: isForPhoto),
      }),
    ),
  );

  @override
  Future<RtcConnection> connect({
    required IceServers servers,
    required bool isRelayOnly,
    required CallMicrophone microphone,
    required CallCamera? camera,
  }) => _translate(() async {
    final peer = await createPeerConnection(_configuration(servers, isRelayOnly: isRelayOnly));
    final audio = microphone as _DeviceMicrophone;
    await peer.addTrack(audio.track, audio.stream);
    final notes = await peer.createDataChannel(
      'notes',
      RTCDataChannelInit()
        ..negotiated = true
        ..id = 0,
    );
    return _DeviceConnection(peer, notes, audio.stream, camera as _DeviceCamera?);
  });

  @override
  Future<void> beginConversation() async {
    await WakelockPlus.enable();
    await _translate(() async {
      if (defaultTargetPlatform == TargetPlatform.android) {
        await Helper.setAndroidAudioConfiguration(AndroidAudioConfiguration.communication);
      }
      await Helper.setSpeakerphoneOnButPreferBluetooth();
    });
  }

  @override
  Future<void> endConversation() async {
    await WakelockPlus.disable();
    if (defaultTargetPlatform == TargetPlatform.android) {
      await _translate(Helper.clearAndroidCommunicationDevice);
    }
  }

  static Map<String, dynamic> _configuration(IceServers servers, {required bool isRelayOnly}) => {
    'iceServers': servers,
    'iceTransportPolicy': isRelayOnly ? 'relay' : 'all',
  };
}

Future<T> _translate<T>(Future<T> Function() body) async {
  try {
    return await body();
  } on String catch (message) {
    throw RtcException(message);
  }
}

final class _DeviceCamera implements CallCamera {
  _DeviceCamera(this._stream, {this.isShared = false});

  final MediaStream _stream;

  /// Whether its stream has the microphone too, which goes on without it.
  final bool isShared;

  MediaStreamTrack get track => _stream.getVideoTracks().first;

  /// The longer side of what it sees, in pixels.
  int get longest {
    final settings = track.getSettings();
    return [settings['width'], settings['height']].whereType<int>().fold(0, max);
  }

  @override
  Widget get preview => _StreamView(_stream, isSized: true);

  @override
  void darken({required bool isDark}) => track.enabled = !isDark;

  @override
  Widget view({bool isMirrored = false, bool isFilled = false}) =>
      _StreamView(_stream, isMirrored: isMirrored, isFilled: isFilled);

  @override
  Future<Uint8List> takePhoto() => _translate(() async {
    final photo = Uint8List.view(await track.captureFrame());
    // The plugin leaves the photo of the document in the cache of the app.
    await File('${(await getTemporaryDirectory()).path}/captureFrame.png').delete();
    return photo;
  });

  @override
  Future<void> close() async {
    await track.stop();
    if (!isShared) {
      await _stream.dispose();
    }
  }
}

final class _DeviceMicrophone implements CallMicrophone {
  _DeviceMicrophone(this.stream);

  final MediaStream stream;

  MediaStreamTrack get track => stream.getAudioTracks().first;

  @override
  void mute({required bool isMuted}) => track.enabled = !isMuted;

  @override
  Future<void> close() async {
    await track.stop();
    await stream.dispose();
  }
}

final class _RemotePicture implements CallPicture {
  const _RemotePicture(this._stream);

  final MediaStream _stream;

  @override
  Widget view({bool isMirrored = false, bool isFilled = false}) =>
      _StreamView(_stream, isMirrored: isMirrored, isFilled: isFilled);
}

final class _DeviceConnection implements RtcConnection {
  _DeviceConnection(this._peer, this._notes, this._stream, this._camera) {
    _peer
      ..onIceCandidate = (found) {
        if (found.candidate case final candidate? when candidate.trim().isNotEmpty) {
          _tell(PathFound(NetworkPath(candidate, mid: found.sdpMid, line: found.sdpMLineIndex)));
        }
      }
      ..onConnectionState = (state) {
        final change = switch (state) {
          RTCPeerConnectionState.RTCPeerConnectionStateConnected => ConnectionChange.connected,
          RTCPeerConnectionState.RTCPeerConnectionStateDisconnected => ConnectionChange.cut,
          RTCPeerConnectionState.RTCPeerConnectionStateFailed => ConnectionChange.failed,
          _ => null,
        };
        if (change != null) {
          _tell(ConnectionChanged(change));
        }
      }
      ..onTrack = (event) {
        if (event.track.kind == 'video' && event.streams.isNotEmpty) {
          _tell(PictureArrived(_RemotePicture(event.streams.first)));
        }
      };
    _notes.onMessage = (_) => _tell(const NoteArrived());
  }

  /// What this side sends of its video at most: a call by coturn costs its server twice this.
  static const _bitrate = 500000;
  static const _longest = 640;

  // The plugin adds a line of video to each description unless it gets other constraints.
  static const _constraints = <String, dynamic>{};

  final RTCPeerConnection _peer;
  final RTCDataChannel _notes;

  /// The stream that the other side takes the sound and the video of this one for.
  final MediaStream _stream;

  /// What sends the video, once the other side offered its place.
  RTCRtpSender? _video;
  _DeviceCamera? _camera;
  final _events = StreamController<RtcEvent>();

  @override
  Stream<RtcEvent> get events => _events.stream;

  void _tell(RtcEvent event) {
    if (!_events.isClosed) {
      _events.add(event);
    }
  }

  @override
  Future<String> offerAgain() => _translate(() async {
    await _peer.restartIce();
    final offer = await _peer.createOffer(_constraints);
    await _peer.setLocalDescription(offer);
    return offer.sdp!;
  });

  @override
  Future<void> rollBack() =>
      _translate(() => _peer.setLocalDescription(RTCSessionDescription('', 'rollback')));

  @override
  Future<String> answer(String offer) => _translate(() async {
    await _peer.setRemoteDescription(RTCSessionDescription(offer, 'offer'));
    if (_video == null) {
      // The place of the video is the one that the offer brings: with a track of its own, a side
      // whose camera is off when the other one comes back would have none.
      final place = (await _peer.getTransceivers()).firstWhere(
        (item) => item.receiver.track?.kind == 'video',
      );
      await place.setDirection(TransceiverDirection.SendRecv);
      await place.sender.setStreams([_stream]);
      _video = place.sender;
      await _showCamera();
    }
    final answer = await _peer.createAnswer(_constraints);
    await _peer.setLocalDescription(answer);
    return answer.sdp!;
  });

  @override
  Future<void> accept(String answer) =>
      _translate(() => _peer.setRemoteDescription(RTCSessionDescription(answer, 'answer')));

  @override
  Future<void> addPath(NetworkPath path) =>
      _translate(() => _peer.addCandidate(RTCIceCandidate(path.candidate, path.mid, path.line)));

  @override
  Future<void> setServers(IceServers servers, {required bool isRelayOnly}) => _translate(
    () =>
        _peer.setConfiguration(DeviceRtcService._configuration(servers, isRelayOnly: isRelayOnly)),
  );

  @override
  Future<void> show(CallCamera? camera) => _translate(() {
    _camera = camera as _DeviceCamera?;
    return _showCamera();
  });

  Future<void> _showCamera() async {
    final (video, camera) = (_video, _camera);
    await video?.replaceTrack(camera?.track);
    if (video == null || camera == null) {
      return;
    }
    final parameters = video.parameters;
    parameters.encodings = [
      for (final encoding in parameters.encodings ?? [RTCRtpEncoding()])
        encoding
          ..maxBitrate = _bitrate
          ..scaleResolutionDownBy = max(1, camera.longest / _longest),
    ];
    await video.setParameters(parameters);
  }

  @override
  Future<void> sendNote() => _notes.state == RTCDataChannelState.RTCDataChannelOpen
      ? _notes.send(RTCDataChannelMessage('changed'))
      : Future.value();

  @override
  Future<void> close() async {
    // It does not end if nobody came to listen.
    unawaited(_events.close());
    await _translate(_peer.close);
    await _translate(_peer.dispose);
  }
}

/// A stream on the screen.
class _StreamView extends StatefulWidget {
  const _StreamView(
    this.stream, {
    this.isMirrored = false,
    this.isFilled = false,
    this.isSized = false,
  });

  final MediaStream stream;
  final bool isMirrored;
  final bool isFilled;

  /// Whether it takes the height that its width asks, and not the one it gets.
  final bool isSized;

  @override
  State<_StreamView> createState() => _StreamViewState();
}

class _StreamViewState extends State<_StreamView> {
  final _renderer = RTCVideoRenderer();
  bool _isReady = false;

  @override
  void initState() {
    super.initState();
    unawaited(_start());
  }

  Future<void> _start() async {
    await _renderer.initialize();
    if (!mounted) {
      return _renderer.dispose();
    }
    _renderer.srcObject = widget.stream;
    setState(() => _isReady = true);
  }

  @override
  void didUpdateWidget(_StreamView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (_isReady && widget.stream != oldWidget.stream) {
      _renderer.srcObject = widget.stream;
    }
  }

  @override
  void dispose() {
    // One that is not ready yet goes when it is.
    if (_isReady) {
      unawaited(_renderer.dispose());
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.isSized
      ? ValueListenableBuilder(
          valueListenable: _renderer,
          builder: (_, video, child) => AspectRatio(aspectRatio: video.aspectRatio, child: child),
          child: _picture(),
        )
      : _picture();

  Widget _picture() => _isReady
      ? RTCVideoView(
          _renderer,
          mirror: widget.isMirrored,
          objectFit: widget.isFilled
              ? RTCVideoViewObjectFit.RTCVideoViewObjectFitCover
              : RTCVideoViewObjectFit.RTCVideoViewObjectFitContain,
        )
      : const SizedBox.expand();
}
