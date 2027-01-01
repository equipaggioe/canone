/// The sizes of the screens (flutter.md, «Tema»).
abstract final class Sizes {
  /// The space between the edge of the screen and its content.
  static const gutter = 16.0;

  /// The space between two blocks.
  static const gap = 16.0;

  /// The space between a title and its text.
  static const tight = 4.0;

  /// The widest the content grows, so its lines stay readable on a tablet.
  static const contentWidth = 480.0;

  /// How much of the height of the screen the camera takes at most.
  static const viewfinderHeight = 0.6;

  /// How much of the height of the screen a call takes, and while a photo is asked for.
  static const callHeight = 0.5;
  static const callSmall = 0.18;

  /// How much of it the video of the person takes, and its width over its height.
  static const callOwn = 0.15;
  static const callOwnRatio = 3 / 4;

  /// How much of the camera the guide takes.
  static const guide = 0.88;

  /// The line of the guide, and the darker one around it.
  static const guideLine = 4.0;
  static const guideOutline = 8.0;

  /// The corners of the camera and of its guide.
  static const corner = 16.0;
}
