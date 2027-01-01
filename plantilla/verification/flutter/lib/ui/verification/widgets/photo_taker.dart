import 'dart:typed_data';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../data/services/camera_service.dart';
import '../../../domain/models/shot.dart';
import '../../../l10n/app_localizations.dart';
import '../../core/themes/sizes.dart';
import '../../core/widgets/command_button.dart';
import '../viewfinder_controller.dart';
import 'guide.dart';

/// The camera of a photo, and then the photo: the person looks at it before sending it.
class PhotoTaker extends ConsumerWidget {
  const PhotoTaker({
    required this.shot,
    required this.viewfinder,
    required this.taken,
    required this.take,
    required this.send,
    required this.onTake,
    required this.onDiscard,
    required this.onSend,
    super.key,
  });

  final Shot shot;
  final ViewfinderController viewfinder;

  /// The photo that was taken, or null while there is none.
  final Uint8List? taken;

  final Mutation<void> take;
  final Mutation<void> send;

  /// Takes the photo with what it gets.
  final void Function(Future<Uint8List> Function() camera) onTake;
  final VoidCallback onDiscard;
  final VoidCallback onSend;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    return ListenableBuilder(
      listenable: viewfinder,
      builder: (context, _) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: Sizes.gap,
        children: switch ((taken, viewfinder.trouble)) {
          (final taken?, _) => _review(l, ref, taken),
          (null, final trouble?) => _explain(l, trouble),
          (null, null) => _aim(l, viewfinder.camera),
        },
      ),
    );
  }

  List<Widget> _aim(AppLocalizations l, OpenCamera? camera) => [
    _Frame(
      shot: shot,
      child: Stack(
        fit: StackFit.expand,
        children: [
          if (camera != null)
            Semantics(
              container: true,
              image: true,
              label: l.cameraView,
              // The width only gives the preview a size to be scaled from.
              child: FittedBox(
                fit: BoxFit.cover,
                child: SizedBox(width: Sizes.contentWidth, child: camera.preview),
              ),
            ),
          Guide(shot),
        ],
      ),
    ),
    Semantics(
      liveRegion: true,
      child: Text(switch ((camera, shot.isOval)) {
        (null, _) => l.cameraOpening,
        (_, true) => l.cameraPlaceFace,
        (_, false) => l.cameraPlaceDocument,
      }),
    ),
    CommandButton(
      command: take,
      label: l.verificationTake,
      onPressed: camera == null ? null : () => onTake(() => viewfinder.takePhoto(shot.ratio)),
    ),
  ];

  List<Widget> _review(AppLocalizations l, WidgetRef ref, Uint8List taken) => [
    _Frame(
      shot: shot,
      child: Image.memory(taken, fit: BoxFit.cover, semanticLabel: l.cameraTaken),
    ),
    Semantics(
      liveRegion: true,
      child: Text(shot.isOval ? l.cameraCheckFace : l.cameraCheckDocument),
    ),
    CommandButton(command: send, label: l.cameraUse, onPressed: onSend),
    OutlinedButton(
      onPressed: ref.watch(send).isPending ? null : onDiscard,
      child: Text(l.cameraRepeat),
    ),
  ];

  List<Widget> _explain(AppLocalizations l, CameraTrouble trouble) => [
    Semantics(
      liveRegion: true,
      child: Text(switch (trouble) {
        CameraTrouble.denied => l.cameraDenied,
        CameraTrouble.missing => l.cameraMissing,
        CameraTrouble.failed => l.cameraFailed,
      }),
    ),
    FilledButton(onPressed: viewfinder.open, child: Text(l.retry)),
  ];
}

/// The box of the photo: what it shows is what the server keeps.
class _Frame extends StatelessWidget {
  const _Frame({required this.shot, required this.child});

  final Shot shot;
  final Widget child;

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: BoxConstraints(
        maxWidth: Sizes.contentWidth,
        maxHeight: MediaQuery.sizeOf(context).height * Sizes.viewfinderHeight,
      ),
      child: AspectRatio(
        aspectRatio: shot.ratio,
        child: ClipRRect(
          borderRadius: BorderRadius.circular(Sizes.corner),
          child: ColoredBox(
            color: Theme.of(context).colorScheme.surfaceContainerHighest,
            child: child,
          ),
        ),
      ),
    ),
  );
}
