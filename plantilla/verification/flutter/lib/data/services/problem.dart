import 'dart:convert';

/// An error answer of the API, with the members of its problem+json (transversal.md, «Errores»).
///
/// An answer without one is of type `about:blank`, with its status.
final class ProblemException implements Exception {
  ProblemException(this.status, Map<String, Object?> problem)
    : type = _text(problem['type']) ?? 'about:blank',
      detail = _text(problem['detail']) ?? _text(problem['title']),
      traceId = _text(problem['traceId']);

  /// Reads an error answer: a problem+json, or any other body, which only gives its status.
  factory ProblemException.fromResponse(int status, String? contentType, String body) {
    final isProblem = contentType?.startsWith('application/problem+json') ?? false;
    final decoded = isProblem ? jsonDecode(body) : null;
    return ProblemException(status, decoded is Map<String, Object?> ? decoded : const {});
  }

  final int status;
  final String type;
  final String? detail;
  final String? traceId;

  // A member whose value has not its type is ignored, as an unknown extension is.
  static String? _text(Object? value) => value is String ? value : null;

  @override
  String toString() => 'ProblemException($status $type: ${detail ?? ''})';
}
