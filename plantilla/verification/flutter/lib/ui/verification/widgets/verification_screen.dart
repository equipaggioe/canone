import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../data/services/api/api.dart';
import '../../../domain/models/verifications.dart';
import '../../../l10n/app_localizations.dart';
import '../../../routing/call_routes.dart';
import '../../../routing/verification_routes.dart';
import '../../core/command.dart';
import '../../core/themes/sizes.dart';
import '../../core/widgets/command_button.dart';
import '../../core/widgets/loaded_view.dart';
import '../view_models/verification_view_model.dart';
import 'verification_texts.dart';

/// The verification of the person: the photos it lacks, or what was decided.
class VerificationScreen extends ConsumerStatefulWidget {
  const VerificationScreen({super.key});

  @override
  ConsumerState<VerificationScreen> createState() => _VerificationScreenState();
}

class _VerificationScreenState extends ConsumerState<VerificationScreen> {
  // Whoever comes back to the app sees what was decided meanwhile.
  late final AppLifecycleListener _lifecycle;

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(onShow: _refresh);
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    super.dispose();
  }

  Future<void> _refresh() => ref.read(verificationViewModelProvider.notifier).refresh();

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(),
    body: SafeArea(
      child: LoadedView(
        title: AppLocalizations.of(context).verificationTitle,
        value: ref.watch(verificationViewModelProvider),
        onRetry: _refresh,
        builder: (verifications) => switch (verifications) {
          Verifications(:final open?) => [
            _OpenVerification(open, photos: verifications.photosOf(open)),
          ],
          Verifications(latest: null) => [const _NoVerification()],
          Verifications(:final latest?) => [_SentVerification(latest, verifications.approved)],
        },
      ),
    ),
  );
}

class _NoVerification extends StatelessWidget {
  const _NoVerification();

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.gap,
      children: [
        Text(l.verificationStartWhy),
        FilledButton(
          onPressed: () => context.push(VerificationRoutes.start),
          child: Text(l.verificationBegin),
        ),
      ],
    );
  }
}

/// The photos of a verification that the person still changes.
class _OpenVerification extends ConsumerWidget {
  const _OpenVerification(this.open, {required this.photos});

  final OwnVerification open;
  final List<IdentityPhoto> photos;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final next = open.missing.firstOrNull;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.gap,
      children: [
        Text(l.verificationDocument(documentText(l, open.document))),
        if (open.reason case final reason?) _Notice(title: l.verificationReturned, text: reason),
        if (photos.isEmpty)
          Text(l.verificationNotTaken)
        else ...[
          for (final photo in photos)
            Card(
              margin: EdgeInsets.zero,
              child: ListTile(
                title: Text(photoText(l, photo)),
                subtitle: Text(
                  open.missing.contains(photo)
                      ? l.verificationPhotoMissing
                      : l.verificationPhotoReady,
                ),
                trailing: const Icon(Icons.photo_camera_outlined),
                onTap: () => context.push(VerificationRoutes.photo(photo)),
              ),
            ),
          if (next != null)
            FilledButton(
              onPressed: () => context.push(VerificationRoutes.photo(next)),
              child: Text(l.verificationContinue),
            )
          else ...[
            Text(l.verificationCheck),
            CommandButton(
              command: VerificationViewModel.send,
              label: l.verificationSubmit,
              onPressed: () => runCommand(
                ref,
                VerificationViewModel.send,
                (transaction) => transaction.get(verificationViewModelProvider.notifier).submit(),
              ),
            ),
          ],
        ],
        TextButton(
          onPressed: () => context.push(VerificationRoutes.start),
          child: Text(l.verificationChange),
        ),
      ],
    );
  }
}

/// What became of a verification that was sent.
class _SentVerification extends StatelessWidget {
  const _SentVerification(this.latest, this.approved);

  final OwnVerification latest;

  /// The one that holds: this one, or an earlier one.
  final OwnVerification? approved;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final expiresAt = approved?.expiresAt;
    final isWaiting = latest.status == VerificationStatus.submitted;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.gap,
      children: [
        switch (latest.status) {
          VerificationStatus.submitted => _Notice(
            title: l.verificationSubmitted,
            text: l.verificationComeBack,
          ),
          VerificationStatus.rejected => _Notice(
            title: l.verificationRejected,
            text: latest.reason ?? '',
          ),
          _ when approved == null => _Notice(title: l.verificationExpired),
          _ => _Notice(
            title: l.verificationApproved,
            text: expiresAt == null ? null : l.verificationUntil(dayText(context, expiresAt)),
          ),
        },
        if (approved != null && latest.status != VerificationStatus.approved)
          Text(
            expiresAt == null
                ? l.verificationHolds
                : l.verificationHoldsUntil(dayText(context, expiresAt)),
          ),
        // flutter.md, «Videollamada»: an app without calls takes this out.
        if (isWaiting) ...[
          Text(l.callOffer),
          OutlinedButton(
            onPressed: () => context.push(CallRoutes.call(CallReason.verification, latest.id)),
            child: Text(l.callOfferLink),
          ),
        ] else
          OutlinedButton(
            onPressed: () => context.push(VerificationRoutes.start),
            child: Text(l.verificationAgain),
          ),
      ],
    );
  }
}

class _Notice extends StatelessWidget {
  const _Notice({required this.title, this.text});

  final String title;
  final String? text;

  @override
  Widget build(BuildContext context) => Card(
    margin: EdgeInsets.zero,
    child: Padding(
      padding: const EdgeInsets.all(Sizes.gutter),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: Sizes.tight,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleMedium),
          if (text case final text?) Text(text),
        ],
      ),
    ),
  );
}
