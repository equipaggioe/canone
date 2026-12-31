import 'package:http/http.dart' show ClientException;

import '../../data/services/camera_service.dart';
import '../../data/services/problem.dart';
import '../../l10n/app_localizations.dart';

// transversal.md, «Errores»: the same domain in every environment.
const _problems = 'https://DOMINIO/api/problems/';

/// What the screen says of [error]: an answer of the API, the network or the camera, with the
/// trace id for a 5xx or a type it does not know. Anything else is a bug.
String errorMessage(AppLocalizations l, Object error) => switch (error) {
  ClientException() => l.errorNetwork,
  CameraTroubleException() => l.cameraFailed,
  ProblemException(type: '${_problems}validation') => l.errorValidation,
  ProblemException(type: '${_problems}image-rejected') => l.errorImageRejected,
  ProblemException(:final type, :final status, :final traceId?)
      when type != 'about:blank' || status >= 500 =>
    '${_statusText(l, status)}\n${l.errorTrace(traceId)}',
  ProblemException(:final status) => _statusText(l, status),
  _ => throw error,
};

String _statusText(AppLocalizations l, int status) => switch (status) {
  401 => l.errorSignedOut,
  403 => l.errorForbidden,
  404 => l.errorNotFound,
  409 => l.errorConflict,
  422 => l.errorValidation,
  429 => l.errorTooMany,
  >= 400 && < 500 => l.errorBadRequest,
  _ => l.errorServer,
};
