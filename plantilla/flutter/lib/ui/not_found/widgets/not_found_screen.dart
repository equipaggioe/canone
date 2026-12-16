import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_localizations.dart';

/// The screen of a route that does not exist.
class NotFoundScreen extends StatelessWidget {
  const NotFoundScreen({required this.path, super.key});

  /// The route that does not exist.
  final String path;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(),
      body: Center(child: Text(AppLocalizations.of(context).notFound(path))),
    );
  }
}
