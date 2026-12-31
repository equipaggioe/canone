import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

import '../../../data/services/api/api.dart';
import '../../../l10n/app_localizations.dart';

// flutter.md, «Verificación»: each repository completes it with what it adds to IdentityDocument
// and to IdentityPhoto, and with its countries. A document or a photo without its text does not
// compile.

String documentText(AppLocalizations l, IdentityDocument document) => switch (document) {
  IdentityDocument.nationalId => l.verificationNationalId,
  IdentityDocument.passport => l.verificationPassport,
};

String photoText(AppLocalizations l, IdentityPhoto photo) => switch (photo) {
  IdentityPhoto.idFront => l.verificationIdFront,
  IdentityPhoto.idBack => l.verificationIdBack,
  IdentityPhoto.passport => l.verificationPassportPage,
  IdentityPhoto.face => l.verificationFace,
};

/// The name of a country, by its ISO 3166-1 code.
String countryText(AppLocalizations l, String code) => switch (code) {
  'MX' => l.countryMexico,
  _ => throw ArgumentError.value(code, 'code', 'is a country without a name'),
};

/// The day of [date], in the time zone of the device.
String dayText(BuildContext context, DateTime date) =>
    DateFormat.yMMMMd(Localizations.localeOf(context).toLanguageTag()).format(date.toLocal());
