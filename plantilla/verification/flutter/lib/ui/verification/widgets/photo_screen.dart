import 'dart:typed_data';

import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../config/verification_providers.dart';
import '../../../config/verified.dart';
import '../../../data/services/api/api.dart';
import '../../../l10n/app_localizations.dart';
import '../../../routing/verification_routes.dart';
import '../../core/command.dart';
import '../../core/themes/sizes.dart';
import '../../core/widgets/screen_title.dart';
import '../view_models/photo_view_model.dart';
import '../viewfinder_controller.dart';
import 'photo_taker.dart';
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
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(Sizes.gutter),
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: Sizes.gap,
            children: [
              ScreenTitle(photoText(AppLocalizations.of(context), widget.photo)),
              PhotoTaker(
                shot: shotOf(widget.photo),
                viewfinder: _viewfinder,
                taken: ref.watch(photoViewModelProvider(widget.photo)),
                take: PhotoViewModel.take,
                send: PhotoViewModel.send,
                onTake: _take,
                onDiscard: ref.read(photoViewModelProvider(widget.photo).notifier).discard,
                onSend: _send,
              ),
            ],
          ),
        ],
      ),
    ),
  );

  Future<void> _take(Future<Uint8List> Function() camera) => runCommand(
    ref,
    PhotoViewModel.take,
    (transaction) =>
        transaction.get(photoViewModelProvider(widget.photo).notifier).capture(camera),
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
