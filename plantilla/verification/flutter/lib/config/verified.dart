import '../data/services/api/api.dart';
import '../domain/models/shot.dart';

// flutter.md, «Verificación»: each repository completes it, as verified.py in the server.

/// The version of the privacy notice of `/privacy` the person accepts, which the server keeps.
const noticeVersion = '2026-12';

// ISO/IEC 7810: a card is ID-1, 85.60 × 53.98 mm, and the page of a passport, ID-3, 125 × 88 mm.
const _card = Shot(side: CameraSide.back, ratio: 3 / 2, guideRatio: 85.6 / 53.98);
const _passport = Shot(side: CameraSide.back, ratio: 3 / 2, guideRatio: 125 / 88);
const _face = Shot(side: CameraSide.front, ratio: 3 / 4, guideRatio: 3 / 4, isOval: true);

/// How [photo] is taken. One the product adds does not compile without its own.
Shot shotOf(IdentityPhoto photo) => switch (photo) {
  IdentityPhoto.idFront || IdentityPhoto.idBack => _card,
  IdentityPhoto.passport => _passport,
  IdentityPhoto.face => _face,
};
