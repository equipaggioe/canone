#!/bin/sh
# comprobaciones/flutter.md: flutter build web regenera web_plugin_registrant.dart al agregar un
# plugin, sin borrar .dart_tool/flutter_build/. Recibe una carpeta vacía donde trabajar.
set -eu
cd "$1"

flutter create --platforms web app > /dev/null
cd app
flutter build web > /dev/null

# Un plugin de pub.dev.
flutter pub add shared_preferences > /dev/null
flutter build web > /dev/null
grep -q shared_preferences_web "$(ls -t .dart_tool/flutter_build/*/web_plugin_registrant.dart | head -n 1)"

# Un plugin por path, al que después se le agrega la plataforma web.
mkdir -p ../plugin/lib
cat > ../plugin/pubspec.yaml << 'EOF'
name: plugin
version: 0.0.1
environment:
  sdk: ^3.14.0
dependencies:
  flutter:
    sdk: flutter
  flutter_web_plugins:
    sdk: flutter
flutter:
  plugin:
    platforms:
      android:
        package: com.example.plugin
        pluginClass: Plugin
EOF
printf 'library;\n' > ../plugin/lib/plugin.dart
cat > ../plugin/lib/plugin_web.dart << 'EOF'
import 'package:flutter_web_plugins/flutter_web_plugins.dart';

class PluginWeb {
  static void registerWith(Registrar registrar) {}
}
EOF
flutter pub add 'plugin:{"path":"../plugin"}' > /dev/null
flutter build web > /dev/null
cat >> ../plugin/pubspec.yaml << 'EOF'
      web:
        pluginClass: PluginWeb
        fileName: plugin_web.dart
EOF
flutter build web > /dev/null
grep -q plugin_web.dart "$(ls -t .dart_tool/flutter_build/*/web_plugin_registrant.dart | head -n 1)"
echo "El registrant incluye los dos plugins"
