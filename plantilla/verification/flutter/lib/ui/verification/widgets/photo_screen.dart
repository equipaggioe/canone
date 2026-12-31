import 'dart:typed_data';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../config/verification_providers.dart';
import '../../../config/verified.dart';
import '../../../data/services/api/api.dart';
import '../../../data/services/camera_service.dart';
import '../../../domain/models/shot.dart';
import '../../../l10n/app_localizations.dart';
import '../../../routing/verification_routes.dart';
import '../../core/command.dart';
import '../../core/themes/sizes.dart';
import '../../core/widgets/command_button.dart';
import '../../core/widgets/screen_title.dart';
import '../view_models/photo_view_model.dart';
import '../viewfinder_controller.dart';
import 'guide.dart';
import 'verification_texts.dart';

/// Where the person takes a photo, looks at it and sends it. It stays from one photo to the next.
class PhotoScreen extends ConsumerStatefulWidget {
  const PhotoScreen({required this.photo, super.key});

  final IdentityPhoto photo;

  @override
  ConsumerState<PhotoScreen> createState() => _PhotoScreenState();
}

class _PhotoScreenState extends ConsumerState<PhotoScreen> {
  late final _viewfinder = ViewfinderController(
    ref.read(cameraServiceProvider),
    shotOf(widget.photo).side,
  );

  @override
  void didUpdateWidget(PhotoScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    _viewfinder.side = shotOf(widget.photo).side;
  }

  @override
  void dispose() {
    _viewfinder.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final shot = shotOf(widget.photo);
    final taken = ref.watch(photoViewModelProvider(widget.photo));
    return Scaffold(
      appBar: AppBar(),
      body: SafeArea(
        child: ListenableBuilder(
          listenable: _viewfinder,
          builder: (context, _) => ListView(
            padding: const EdgeInsets.all(Sizes.gutter),
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                spacing: Sizes.gap,
                children: [
                  ScreenTitle(photoText(l, widget.photo)),
                  ...switch ((taken, _viewfinder.trouble)) {
                    (final taken?, _) => _review(l, shot, taken),
                    (null, final trouble?) => _explain(l, trouble),
                    (null, null) => _aim(l, shot, _viewfinder.camera),
                  },
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  List<Widget> _aim(AppLocalizations l, Shot shot, OpenCamera? camera) => [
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
      command: PhotoViewModel.take,
      label: l.verificationTake,
      onPressed: camera == null ? null : () => _take(shot),
    ),
  ];

  List<Widget> _review(AppLocalizations l, Shot shot, Uint8List taken) => [
    _Frame(
      shot: shot,
      child: Image.memory(taken, fit: BoxFit.cover, semanticLabel: l.cameraTaken),
    ),
    Semantics(
      liveRegion: true,
      child: Text(shot.isOval ? l.cameraCheckFace : l.cameraCheckDocument),
    ),
    CommandButton(command: PhotoViewModel.send, label: l.cameraUse, onPressed: _send),
    OutlinedButton(
      onPressed: ref.watch(PhotoViewModel.send).isPending
          ? null
          : ref.read(photoViewModelProvider(widget.photo).notifier).discard,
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
    FilledButton(onPressed: _viewfinder.open, child: Text(l.retry)),
  ];

  Future<void> _take(Shot shot) => runCommand(
    ref,
    PhotoViewModel.take,
    (transaction) => transaction
        .get(photoViewModelProvider(widget.photo).notifier)
        .capture(() => _viewfinder.takePhoto(shot.ratio)),
  );

  Future<void> _send() async {
    final next = await runCommand(
      ref,
      PhotoViewModel.send,
      (transaction) => transaction.get(photoViewModelProvider(widget.photo).notifier).submit(),
    );
    if (!mounted || ref.read(PhotoViewModel.send) is! MutationSuccess) {
      return;
    }
    if (next == null) {
      context.go(VerificationRoutes.verification);
    } else {
      context.replace(VerificationRoutes.photo(next));
    }
  }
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
