import 'package:material_ui/material_ui.dart';

/// The first screen, at `/`, still empty.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(appBar: AppBar(title: const Text('PRODUCTO')));
  }
}
