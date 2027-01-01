import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_localizations.dart';
import '../../core/themes/sizes.dart';
import '../video_call_controller.dart';

/// A call: how it goes, the video of both sides, and what the person does with its own.
class CallView extends StatelessWidget {
  const CallView({
    required this.call,
    required this.isSmall,
    required this.onRetry,
    required this.onHangUp,
    super.key,
  });

  final VideoCallController call;

  /// Leaves room for something else on the screen, as a photo that is asked for.
  final bool isSmall;
  final VoidCallback onRetry;
  final VoidCallback onHangUp;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final status = call.status;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.gap,
      children: [
        Semantics(
          liveRegion: true,
          child: Text(switch (status) {
            CallStatus.opening => l.callOpening,
            CallStatus.denied => l.callDenied,
            CallStatus.broken => l.callBroken,
            CallStatus.waiting => l.callWaiting,
            CallStatus.connecting => l.callConnecting,
            CallStatus.connected => l.callConnected,
            CallStatus.reconnecting => l.callReconnecting,
            CallStatus.ended => l.callEnded,
            CallStatus.elsewhere => l.callElsewhere,
            CallStatus.failed => l.callFailed,
          }, style: Theme.of(context).textTheme.titleMedium),
        ),
        if (status == CallStatus.denied || status == CallStatus.broken)
          FilledButton(onPressed: onRetry, child: Text(l.retry)),
        if (call.isOpen) ...[_Pictures(call, isSmall: isSmall), _Controls(call, onHangUp)],
      ],
    );
  }
}

/// The video of the operator, and over it the one of the person.
class _Pictures extends StatelessWidget {
  const _Pictures(this.call, {required this.isSmall});

  final VideoCallController call;
  final bool isSmall;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final height = MediaQuery.sizeOf(context).height;
    return ClipRRect(
      borderRadius: BorderRadius.circular(Sizes.corner),
      child: ColoredBox(
        color: Theme.of(context).colorScheme.surfaceContainerHighest,
        child: SizedBox(
          height: height * (isSmall ? Sizes.callSmall : Sizes.callHeight),
          child: Stack(
            fit: StackFit.expand,
            children: [
              if (call.remote case final remote?)
                Semantics(container: true, image: true, label: l.callRemote, child: remote.view()),
              if (call.local case final local? when !isSmall)
                Align(
                  alignment: AlignmentDirectional.bottomEnd,
                  child: Padding(
                    padding: const EdgeInsets.all(Sizes.gutter),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(Sizes.corner),
                      child: SizedBox(
                        height: height * Sizes.callOwn,
                        width: height * Sizes.callOwn * Sizes.callOwnRatio,
                        child: Semantics(
                          container: true,
                          image: true,
                          label: l.callLocal,
                          child: local.view(isMirrored: true, isFilled: true),
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Controls extends StatelessWidget {
  const _Controls(this.call, this.onHangUp);

  final VideoCallController call;
  final VoidCallback onHangUp;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final colors = Theme.of(context).colorScheme;
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: [
        IconButton.filledTonal(
          tooltip: call.isMuted ? l.callUnmute : l.callMute,
          icon: Icon(call.isMuted ? Icons.mic_off : Icons.mic),
          onPressed: () => call.mute(isMuted: !call.isMuted),
        ),
        IconButton.filledTonal(
          tooltip: call.isDark ? l.callLighten : l.callDarken,
          icon: Icon(call.isDark ? Icons.videocam_off : Icons.videocam),
          onPressed: () => call.darken(isDark: !call.isDark),
        ),
        IconButton.filled(
          tooltip: l.callHangUp,
          icon: const Icon(Icons.call_end),
          style: IconButton.styleFrom(
            backgroundColor: colors.error,
            foregroundColor: colors.onError,
          ),
          onPressed: onHangUp,
        ),
      ],
    );
  }
}
