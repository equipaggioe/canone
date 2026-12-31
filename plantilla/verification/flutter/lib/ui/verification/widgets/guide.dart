import 'package:material_ui/material_ui.dart';

import '../../../domain/models/shot.dart';
import '../../core/themes/sizes.dart';

/// The outline of what goes in a photo, over the camera.
class Guide extends StatelessWidget {
  const Guide(this.shot, {super.key});

  final Shot shot;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return CustomPaint(
      painter: _GuidePainter(shot, line: colors.onInverseSurface, outline: colors.inverseSurface),
    );
  }
}

class _GuidePainter extends CustomPainter {
  const _GuidePainter(this.shot, {required this.line, required this.outline});

  final Shot shot;
  final Color line;
  final Color outline;

  @override
  void paint(Canvas canvas, Size size) {
    final inside = applyBoxFit(
      BoxFit.contain,
      Size(shot.guideRatio, 1),
      size * Sizes.guide,
    ).destination;
    final area = Alignment.center.inscribe(inside, Offset.zero & size);
    // The two colors contrast with each other, so the guide shows over any picture.
    for (final (color, width) in [(outline, Sizes.guideOutline), (line, Sizes.guideLine)]) {
      final paint = Paint()
        ..color = color
        ..strokeWidth = width
        ..style = PaintingStyle.stroke;
      if (shot.isOval) {
        canvas.drawOval(area, paint);
      } else {
        canvas.drawRRect(
          RRect.fromRectAndRadius(area, const Radius.circular(Sizes.corner)),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(_GuidePainter old) =>
      old.shot != shot || old.line != line || old.outline != outline;
}
