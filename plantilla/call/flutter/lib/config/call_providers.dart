import 'package:riverpod_annotation/riverpod_annotation.dart';

import '../data/repositories/call_repository.dart';
import '../data/services/api/api.dart';
import '../data/services/room_service.dart';
import '../data/services/rtc_service.dart';
import 'api_base_url.dart';
import 'verification_providers.dart';

part 'call_providers.g.dart';

/// The only source of the calls.
@Riverpod(keepAlive: true)
CallRepository callRepository(Ref ref) => RemoteCallRepository(
  VideoCallsClient(ref.watch(httpClientProvider), baseUrl: ref.watch(apiBaseUrlProvider)),
);

/// The rooms of Equipaggio.
@Riverpod(keepAlive: true)
RoomService roomService(Ref ref) => const RemoteRoomService();

/// WebRTC, in this device.
@Riverpod(keepAlive: true)
RtcService rtcService(Ref ref) => const DeviceRtcService();
