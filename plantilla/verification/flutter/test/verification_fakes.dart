import 'dart:typed_data';

import 'package:flutter/widgets.dart';
import 'package:PIEZA/data/repositories/verification_repository.dart';
import 'package:PIEZA/data/services/api/api.dart';
import 'package:PIEZA/data/services/camera_service.dart';
import 'package:PIEZA/domain/models/shot.dart';
import 'package:PIEZA/domain/models/verifications.dart';

/// What the product of the tests takes.
const countries = [
  CountryDocuments(
    country: 'MX',
    documents: [
      DocumentPhotos(
        document: IdentityDocument.nationalId,
        photos: [IdentityPhoto.idFront, IdentityPhoto.idBack, IdentityPhoto.face],
      ),
      DocumentPhotos(
        document: IdentityDocument.passport,
        photos: [IdentityPhoto.passport, IdentityPhoto.face],
      ),
    ],
  ),
];

/// A verification of a national ID.
OwnVerification verification({
  VerificationStatus status = VerificationStatus.draft,
  String? reason,
  DateTime? expiresAt,
  List<IdentityPhoto> missing = const [],
}) => OwnVerification(
  id: '0b0e6f4e-5a43-4c3b-9d2e-6f1f6f2b1a01',
  country: 'MX',
  document: IdentityDocument.nationalId,
  status: status,
  reason: reason,
  createdAt: DateTime.utc(2026, 12, 30),
  submittedAt: null,
  decidedAt: null,
  expiresAt: expiresAt,
  missing: missing,
);

/// A [VerificationRepository] in memory, which answers as the server.
class FakeVerificationRepository implements VerificationRepository {
  FakeVerificationRepository({this.latest, this.approved});

  OwnVerification? latest;
  OwnVerification? approved;

  /// What the next call throws.
  Exception? failure;
  final List<(String, VerificationPut)> started = [];
  final List<IdentityPhoto> sent = [];

  @override
  Future<Verifications> fetch() async {
    _check();
    return Verifications(countries: countries, latest: latest, approved: approved);
  }

  @override
  Future<void> start(String id, VerificationPut document) async {
    _check();
    started.add((id, document));
    latest = verification(missing: countries.first.documents.first.photos);
  }

  @override
  Future<void> sendPhoto(String id, IdentityPhoto photo, Uint8List bytes) async {
    _check();
    sent.add(photo);
    latest = verification(missing: [...latest!.missing]..remove(photo));
  }

  @override
  Future<void> submit(String id) async {
    _check();
    latest = verification(status: VerificationStatus.submitted);
  }

  void _check() {
    if (failure case final thrown?) {
      failure = null;
      throw thrown;
    }
  }
}

/// A [CameraService] whose cameras take [photo], or that does not open for [trouble].
class FakeCameraService implements CameraService {
  FakeCameraService({required this.photo});

  final Uint8List photo;
  CameraTrouble? trouble;
  final List<CameraSide> opened = [];
  int closed = 0;

  /// Stops the camera that is open, as another app does.
  late void Function() lose;

  @override
  Future<OpenCamera> open(CameraSide side, {required void Function() onLost}) async {
    if (trouble case final trouble?) {
      throw CameraTroubleException(trouble);
    }
    opened.add(side);
    lose = onLost;
    return _FakeCamera(this);
  }
}

class _FakeCamera implements OpenCamera {
  _FakeCamera(this._service);

  final FakeCameraService _service;

  @override
  Widget get preview => const AspectRatio(aspectRatio: 9 / 16);

  @override
  Future<Uint8List> takePhoto() async => _service.photo;

  @override
  Future<void> close() async => _service.closed++;
}
