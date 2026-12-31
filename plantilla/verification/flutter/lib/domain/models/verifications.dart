import 'package:freezed_annotation/freezed_annotation.dart';

import '../../data/services/api/api.dart';

part 'verifications.freezed.dart';

/// What the product takes, and what the person sent of it.
@freezed
sealed class Verifications with _$Verifications {
  const factory Verifications({
    required List<CountryDocuments> countries,

    /// The last one the person started.
    required OwnVerification? latest,

    /// The one that holds.
    required OwnVerification? approved,
  }) = _Verifications;

  const Verifications._();

  /// The one the person still changes: a draft, or one with photos to repeat.
  OwnVerification? get open => switch (latest?.status) {
    VerificationStatus.draft || VerificationStatus.returned => latest,
    _ => null,
  };

  /// The documents that the product takes from [country].
  List<DocumentPhotos> documentsOf(String? country) => [
    for (final item in countries)
      if (item.country == country) ...item.documents,
  ];

  /// The photos that [verification] asks for; none if the product no longer takes its document.
  List<IdentityPhoto> photosOf(OwnVerification verification) => [
    for (final item in documentsOf(verification.country))
      if (item.document == verification.document) ...item.photos,
  ];
}
