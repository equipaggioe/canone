import 'package:flutter_riverpod/experimental/mutation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../config/api_base_url.dart';
import '../../../config/verification_providers.dart';
import '../../../data/services/api/api.dart';
import '../../../domain/models/verifications.dart';
import '../../../l10n/app_localizations.dart';
import '../../../routing/verification_routes.dart';
import '../../core/command.dart';
import '../../core/themes/sizes.dart';
import '../../core/widgets/command_button.dart';
import '../../core/widgets/loaded_view.dart';
import '../view_models/start_view_model.dart';
import 'verification_texts.dart';

/// Where the person picks its document and consents to the use of its photos.
class StartScreen extends ConsumerWidget {
  const StartScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) => Scaffold(
    appBar: AppBar(),
    body: SafeArea(
      child: LoadedView(
        title: AppLocalizations.of(context).verificationStartTitle,
        value: ref.watch(startViewModelProvider),
        onRetry: () => ref.refresh(verificationsProvider.future),
        builder: (verifications) => [_StartForm(verifications)],
      ),
    ),
  );
}

class _StartForm extends ConsumerStatefulWidget {
  const _StartForm(this.verifications);

  final Verifications verifications;

  @override
  ConsumerState<_StartForm> createState() => _StartFormState();
}

class _StartFormState extends ConsumerState<_StartForm> {
  late String? _country =
      widget.verifications.open?.country ?? widget.verifications.countries.firstOrNull?.country;
  late IdentityDocument? _document = widget.verifications.open?.document;
  bool _hasConsented = false;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final titles = Theme.of(context).textTheme.titleMedium;
    final documents = widget.verifications.documentsOf(_country);
    final taken = documents.where((item) => item.document == _document).firstOrNull;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Sizes.gap,
      children: [
        Text(l.verificationStartWhy),
        if (widget.verifications.countries.length > 1)
          DropdownButtonFormField(
            initialValue: _country,
            decoration: InputDecoration(labelText: l.verificationCountry),
            items: [
              for (final CountryDocuments(:country) in widget.verifications.countries)
                DropdownMenuItem(value: country, child: Text(countryText(l, country))),
            ],
            onChanged: (country) => setState(() => _country = country),
          ),
        RadioGroup(
          groupValue: _document,
          onChanged: (document) => setState(() => _document = document),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(l.verificationPick, style: titles),
              for (final DocumentPhotos(:document) in documents)
                RadioListTile(
                  value: document,
                  title: Text(documentText(l, document)),
                  contentPadding: EdgeInsets.zero,
                ),
            ],
          ),
        ),
        if (taken != null)
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: Sizes.tight,
            children: [
              Text(l.verificationAsked, style: titles),
              for (final photo in taken.photos) Text('• ${photoText(l, photo)}'),
            ],
          ),
        CheckboxListTile(
          value: _hasConsented,
          onChanged: (value) => setState(() => _hasConsented = value ?? false),
          title: Text(l.verificationConsent),
          controlAffinity: ListTileControlAffinity.leading,
          contentPadding: EdgeInsets.zero,
        ),
        TextButton(onPressed: _openNotice, child: Text(l.verificationNotice)),
        CommandButton(
          command: StartViewModel.start,
          label: l.verificationContinue,
          onPressed: taken == null || !_hasConsented ? null : () => _start(taken.document),
        ),
      ],
    );
  }

  // The notice is of the landing, at the root of the domain.
  Future<void> _openNotice() => launchUrl(ref.read(apiBaseUrlProvider).resolve('/privacy'));

  Future<void> _start(IdentityDocument document) async {
    await runCommand(
      ref,
      StartViewModel.start,
      (transaction) =>
          transaction.get(startViewModelProvider.notifier).submit(_country!, document),
    );
    if (mounted && ref.read(StartViewModel.start) is MutationSuccess) {
      context.go(VerificationRoutes.verification);
    }
  }
}
