import 'package:freezed_annotation/freezed_annotation.dart';

part 'shot.freezed.dart';

/// The side of the device a camera is on.
enum CameraSide {
  /// The one that looks away from the person.
  back,

  /// The one that looks at the person.
  front,
}

/// How a photo is taken: with which camera, and what the guide over it looks like.
@freezed
sealed class Shot with _$Shot {
  const factory Shot({
    required CameraSide side,

    /// The width of the photo over its height.
    required double ratio,

    /// The width of what goes inside the guide over its height.
    required double guideRatio,

    /// Whether the guide is an oval, for a face, and not a frame, for a document.
    @Default(false) bool isOval,
  }) = _Shot;
}
