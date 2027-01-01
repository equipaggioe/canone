import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../config/verified.dart';
import '../../../data/services/api/api.dart';
import '../../../l10n/app_localizations.dart';
import '../../core/command.dart';
import '../../core/themes/sizes.dart';
import '../../verification/viewfinder_controller.dart';
import '../../verification/widgets/photo_taker.dart';
import '../../verification/widgets/verification_texts.dart';
import '../lent_camera_service.dart';
import '../video_call_controller.dart';
import '../view_models/call_photo_view_model.dart';

/// The photo that the operator asks for, which the person takes without leaving the call.
class CallPhoto extends ConsumerStatefulWidget {
  const CallPhoto({
    required this.call,
    required this.callId,
    required this.photo,
    required this.onSent,
    super.key,
  });

  final VideoCallController call;
  final String callId;
  final String photo;
  final VoidCallback onSent;

  @override
  ConsumerState<CallPhoto> createState() => _CallPhotoState();
}

class _CallPhotoState extends ConsumerState<CallPhoto> {
  late final _photo = IdentityPhoto.fromJson(widget.photo);
  ViewfinderController? _viewfinder;

  @override
  void dispose() {
    _close();
    super.dispose();
  }

  /// The call gets its camera back.
  void _close() {
    if (_viewfinder case final viewfinder?) {
      _viewfinder = null;
      viewfinder.dispose();
      unawaited(widget.call.reclaim());
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final provider = callPhotoViewModelProvider(widget.callId, widget.photo);
    final taken = ref.watch(provider);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.gap,
      children: [
        Semantics(
          liveRegion: true,
          header: true,
          child: Text(
            l.callPhotoAsked(photoText(l, _photo)),
            style: Theme.of(context).textTheme.titleLarge,
          ),
        ),
        if (_viewfinder case final viewfinder?) ...[
          Text(l.callPhotoSeen),
          PhotoTaker(
            shot: shotOf(_photo),
            viewfinder: viewfinder,
            taken: taken,
            take: CallPhotoViewModel.take,
            send: CallPhotoViewModel.send,
            onTake: (camera) => runCommand(
              ref,
              CallPhotoViewModel.take,
              (transaction) => transaction.get(provider.notifier).capture(camera),
            ),
            onDiscard: ref.read(provider.notifier).discard,
            onSend: _send,
          ),
          TextButton(onPressed: () => setState(_close), child: Text(l.callPhotoCancel)),
        ] else
          FilledButton(
            onPressed: () => setState(
              () => _viewfinder = ViewfinderController(
                LentCameraService(widget.call),
                shotOf(_photo).side,
              ),
            ),
            child: Text(l.verificationTake),
          ),
      ],
    );
  }

  Future<void> _send() async {
    final provider = callPhotoViewModelProvider(widget.callId, widget.photo);
    final sent = await runCommand(ref, CallPhotoViewModel.send, (transaction) async {
      await transaction.get(provider.notifier).submit();
      return true;
    });
    if (mounted && sent != null) {
      setState(_close);
      widget.onSent();
    }
  }
}
