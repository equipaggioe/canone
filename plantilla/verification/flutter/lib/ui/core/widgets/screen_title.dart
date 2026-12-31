import 'package:material_ui/material_ui.dart';

/// The title of a screen, in its content: an [AppBar] cuts a long one when the text is large.
class ScreenTitle extends StatelessWidget {
  const ScreenTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) =>
      Semantics(header: true, child: Text(text, style: Theme.of(context).textTheme.headlineSmall));
}
