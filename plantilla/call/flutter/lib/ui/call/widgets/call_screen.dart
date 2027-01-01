import 'dart:async';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../config/call_providers.dart';
import '../../../data/services/api/api.dart';
import '../../../domain/models/call_standing.dart';
import '../../../l10n/app_localizations.dart';
import '../../core/command.dart';
import '../../core/error_message.dart';
import '../../core/themes/sizes.dart';
import '../../core/widgets/error_line.dart';
import '../../core/widgets/loaded_view.dart';
import '../../core/widgets/screen_title.dart';
import '../video_call_controller.dart';
import '../view_models/call_view_model.dart';
import 'call_reasons.dart';
import 'call_view.dart';

/// Where a person calls an operator, waits and talks.
class CallScreen extends ConsumerStatefulWidget {
  const CallScreen({required this.reason, this.subjectId, super.key});

  final CallReason reason;

  /// What the call is about, if its reason needs it.
  final String? subjectId;

  @override
  ConsumerState<CallScreen> createState() => _CallScreenState();
}

class _CallScreenState extends ConsumerState<CallScreen> {
  late final _provider = callViewModelProvider(widget.reason, widget.subjectId);
  VideoCallController? _call;

  @override
  void dispose() {
    _call?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final standing = ref.watch(_provider);
    // Kept while the screen is open: without somebody who looks, a command forgets what failed.
    ref
      ..watch(CallViewModel.start)
      ..watch(CallViewModel.hangUp);
    final text = callReasonText(l, standing.value?.current?.reason ?? widget.reason);
    final call = _call;
    if (call == null) {
      return Scaffold(
        appBar: AppBar(),
        body: SafeArea(
          child: LoadedView(
            title: text.title,
            value: standing,
            onRetry: ref.read(_provider.notifier).refresh,
            builder: (standing) => _before(l, text, standing),
          ),
        ),
      );
    }
    return ListenableBuilder(
      listenable: call,
      builder: (context, _) => PopScope(
        // To leave the call, the person hangs up.
        canPop: !call.isOpen,
        onPopInvokedWithResult: (didPop, _) {
          if (!didPop) {
            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l.callLeave)));
          }
        },
        child: Scaffold(
          appBar: AppBar(),
          body: SafeArea(
            child: ListView(
              padding: const EdgeInsets.all(Sizes.gutter),
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  spacing: Sizes.gap,
                  children: _during(l, text, call, standing.value),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  List<Widget> _before(AppLocalizations l, CallReasonText text, CallStanding standing) => [
    Text(text.about),
    if (!standing.isOpen)
      Semantics(
        liveRegion: true,
        child: Card(
          margin: EdgeInsets.zero,
          child: ListTile(title: Text(l.callNobody), subtitle: Text(text.hours)),
        ),
      )
    else ...[
      FilledButton(
        onPressed: _enter,
        child: Text(standing.current == null ? l.callStart : l.callResume),
      ),
      if (ref.read(CallViewModel.start) case MutationError(:final error))
        ErrorLine(errorMessage(l, error)),
    ],
  ];

  List<Widget> _during(
    AppLocalizations l,
    CallReasonText text,
    VideoCallController call,
    CallStanding? standing,
  ) {
    final current = standing?.current;
    final photo = switch (current) {
      OwnVideoCall(:final id, :final reason, :final asked?) when call.isOpen => callPhoto(
        reason,
        call: call,
        callId: id,
        photo: asked,
        onSent: () => unawaited(_told(call)),
      ),
      _ => null,
    };
    final failure = switch (ref.read(CallViewModel.hangUp)) {
      MutationError(:final error) => error,
      _ => null,
    };
    return [
      // The photo takes the place of the title: its camera and its button stay in sight.
      photo ?? ScreenTitle(text.title),
      CallView(
        key: const ValueKey('call'),
        call: call,
        isSmall: photo != null,
        onRetry: () => unawaited(_start(call)),
        onHangUp: () => unawaited(_hangUp(call)),
      ),
      if (call.status.isOver) ...[
        if (failure != null) ErrorLine(errorMessage(l, failure)),
        // A call that somebody ended does not come back: a new one starts from the screen before.
        if (call.status != CallStatus.ended || failure != null)
          FilledButton(onPressed: _enter, child: Text(l.callResume)),
      ],
    ];
  }

  void _enter() {
    final viewModel = ref.read(_provider.notifier);
    final call = VideoCallController(
      ref.read(rtcServiceProvider),
      ref.read(roomServiceProvider),
      enter: viewModel.enter,
      onChange: viewModel.refresh,
    );
    final before = _call;
    CallViewModel.hangUp.reset(ref);
    setState(() => _call = call);
    before?.dispose();
    unawaited(_start(call));
  }

  Future<void> _start(VideoCallController call) async {
    final started = await runCommand(ref, CallViewModel.start, (_) async {
      await call.start();
      return true;
    });
    if (started != null || !mounted || call != _call) {
      return;
    }
    // The server says why: nobody attends any more, or the call ended.
    await ref.read(_provider.notifier).refresh();
    if (mounted && call == _call) {
      setState(() => _call = null);
      call.dispose();
    }
  }

  Future<void> _hangUp(VideoCallController call) async {
    // The camera goes off at once, whatever the server answers.
    call.close();
    await runCommand(
      ref,
      CallViewModel.hangUp,
      (transaction) => transaction.get(_provider.notifier).end(),
    );
  }

  Future<void> _told(VideoCallController call) async {
    await call.notifyPeer();
    await ref.read(_provider.notifier).refresh();
  }
}
