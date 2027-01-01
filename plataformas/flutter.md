# Flutter

Una app en Flutter.

## Proyecto

- La app es para Android y para iOS, y para escritorio y la web si el repositorio lo elige. En la web es una PWA en su propia ruta ([Web](#web)).
- `pubspec.yaml` declara exactos flutter_riverpod y riverpod_annotation, y en `dev_dependencies`, riverpod_generator: las mutations de Riverpod son experimentales y pueden cambiar sin una versión mayor. [Riverpod 3.5.0](https://raw.githubusercontent.com/rrousselGit/riverpod/flutter_riverpod-v3.5.0/website/docs/concepts2/mutations.mdx)
- Las demás dependencias van exactas o con `^`.
- CI corre `dart run dependency_validator`, que falla con un paquete importado sin declarar o una dependencia que no se usa ([stack.md](../stack.md#qué-entra)). Corre después de swagger_parser y build_runner: solo el código que generan usa dependencias como http y freezed_annotation, y antes de generarlo parecen sin usar. `pubspec.yaml` lleva `dependency_validator:` con `allow_pins: true`: sin él, también falla con cada versión exacta, y las de Riverpod lo son.
- `environment.sdk` de `pubspec.yaml` es `^` y la versión de Dart de [stack.md](../stack.md#flutter), la que trae Flutter: fija la versión del lenguaje con que se compila el código.
- El JDK, Gradle, AGP y Kotlin son los de Android en [stack.md](../stack.md#android), con su `gradle-wrapper.properties` en `android/gradle/wrapper/`. AGP y Kotlin se declaran en `android/settings.gradle.kts`.
- `android/gradle.properties` lleva `kotlin.incremental=false`: en Windows, con la caché de pub en otro disco que la app, la compilación incremental de Kotlin no puede relacionar las fuentes de los plugins con `build/` y falla con «Could not close incremental caches». Después de esa falla, el daemon de Kotlin sigue fallando aunque la caché vuelva al mismo disco, hasta que se detiene. Comprobado el 2026-12-16 con Flutter 3.50.1: `flutter build apk --debug` del esqueleto, con `PUB_CACHE` en D: y la app en C:, falla, y con `PUB_CACHE` en C: compila. [*Fix: Daemon compilation failed: null in a Flutter Android Gradle build*](https://startdebugging.net/2026/09/fix-daemon-compilation-failed-null-in-a-flutter-android-gradle-build/)
- `pubspec.yaml` fija analyzer en `dependency_overrides`, con la versión de [stack.md](../stack.md#flutter): con la 14.8.0, que pub resuelve sin ese límite, build_runner 2.17.1 falla en toda app con `NoSuchMethodError: Class '_Resource' has no instance getter 'provider'`. [dart-lang/build#5296](https://github.com/dart-lang/build/issues/5296)
- Lo que genera build_runner, `*.g.dart` y `*.freezed.dart`, y lo que genera swagger_parser, en `lib/data/services/api/`, no se versiona, y CI revisa el formato antes de generarlo: riverpod_generator no escribe con líneas de 99.
- `analysis_options.yaml` excluye del análisis `lib/data/services/api/`: lo que genera swagger_parser no pasa las reglas de «Nombres» ni de «Estilo».
- `analysis_options.yaml` excluye del análisis `lib/l10n/app_localizations*.dart`: lo que genera `gen-l10n` usa los delegados de flutter_localizations, obsoletos en Flutter 3.50.
- `analysis_options.yaml` excluye del análisis `build/` y las carpetas de cada plataforma, `android/`, `ios/`, `web/`, `windows/`, `macos/` y `linux/`: si falta la exclusión de una que la app tiene, `flutter pub get` y `flutter analyze` la agregan, y la copia deja de ser la canónica. [Flutter 3.50.1](https://raw.githubusercontent.com/flutter/flutter/3.50.1/packages/flutter_tools/lib/src/migrations/analysis_options_migration.dart)

```text
<pieza>/
  .gitignore
  pubspec.yaml
  pubspec.lock
  analysis_options.yaml
  l10n.yaml
  swagger_parser.yaml
  lib/
    main.dart
    config/
    l10n/             los textos, en archivos ARB
    routing/          el GoRouter y sus rutas
    data/
      repositories/
      services/       el cliente de la API
        api/          lo que genera swagger_parser
    domain/
      models/         los modelos con freezed
    ui/
      core/
        themes/       el tema claro y el oscuro
      <función>/
        view_models/
        widgets/
  test/
  android/
    settings.gradle.kts
    key.properties
    gradle/
      wrapper/
        gradle-wrapper.properties
    app/
      build.gradle.kts
      src/
        main/
          AndroidManifest.xml
          kotlin/<paquete>/
            App.kt    la Application, que crea los canales de notificación
          res/
            xml/
              backup_rules.xml
              data_extraction_rules.xml
              locales_config.xml
  ios/
    ExportOptions.plist
    Runner.xcodeproj/
```

Plantilla: [plantilla/flutter/](../plantilla/flutter/): `analysis_options.yaml`, con el analizador, sus reglas y el ancho de `dart format`, que se copia sin editar, y `.gitignore`. Encima de lo que deja `flutter create` para Android e iOS van, como punto de partida, `pubspec.yaml`, `l10n.yaml`, `swagger_parser.yaml`, `android/settings.gradle.kts`, `android/gradle.properties` con `kotlin.incremental=false`, `android/app/src/main/AndroidManifest.xml` con `android:localeConfig` y su `res/xml/locales_config.xml`, `ios/ExportOptions.plist`, `lib/main.dart`, la comprobación de `API_BASE_URL` en `lib/config/api_base_url.dart`, el `ThemeRepository` en `SharedPreferencesAsync` y su ViewModel en `ui/core/themes/`, el `GoRouter` de `lib/routing/router.dart`, `lib/l10n/app_es.arb`, la pantalla de inicio y la de una ruta que no existe, y sus pruebas en `test/`, con el `gradle-wrapper.properties` de [plantilla/android/](../plantilla/android/): la app abre una pantalla vacía y pasa sus pruebas.

## Estilo

Estándares: de Effective Dart, [*Style*](../fuentes/dart/effective-dart-style.md) y [*Usage*](../fuentes/dart/effective-dart-usage.md).

- El analizador incluye la [lista de flutter_lints](https://raw.githubusercontent.com/flutter/packages/flutter_lints-v6.0.0/packages/flutter_lints/lib/flutter.yaml), y CI corre `dart analyze --fatal-infos`: un aviso de nivel info también rompe CI.
- Las líneas tienen hasta 99 caracteres, el `page_width` de `dart format`, salvo una URI o una ruta dentro de un comentario o de una cadena, y una cadena de varias líneas: es el ancho de las páginas de Python y de SvelteKit.
- El código cumple *DO follow a consistent rule for `var` and `final` on local variables* con `final` en toda variable local que no se reasigna, también la de un `for`-`in` y la de un patrón, y `var` en la que se reasigna ([Usage, *DO follow a consistent rule for `var` and `final` on local variables*](../fuentes/dart/effective-dart-usage.md)).
- El código cumple *PREFER using interpolation to compose strings and values*, *AVOID using curly braces in interpolation when not needed* y *AVOID using `Iterable.forEach()` with a function literal* ([Usage, *PREFER using interpolation to compose strings and values*](../fuentes/dart/effective-dart-usage.md), [*AVOID using curly braces in interpolation when not needed*](../fuentes/dart/effective-dart-usage.md) y [*AVOID using `Iterable.forEach()` with a function literal*](../fuentes/dart/effective-dart-usage.md)).
- Una variable que necesita saber si ya se inicializó no es `late`: es nullable y se compara con `null` o, si `null` es un valor válido, lleva un booleano aparte ([Usage, *AVOID `late` variables if you need to check whether they are initialized*](../fuentes/dart/effective-dart-usage.md)).
- `cast()` se usa solo si la colección no puede crearse con su tipo, castear cada elemento al recorrerla ni copiarse con `List<T>.from()`: es perezoso y revisa el tipo en cada operación ([Usage, *AVOID using `cast()`*](../fuentes/dart/effective-dart-usage.md)).
- Una clase no guarda lo que puede calcular de sus otros campos, salvo la caché de un cálculo lento, con un comentario que la explica ([Usage, *AVOID storing what you can calculate*](../fuentes/dart/effective-dart-usage.md)).
- Una propiedad que el código de fuera lee y no asigna es un campo `final`, salvo que la clase la reasigne fuera del constructor ([Usage, *PREFER using a `final` field to make a read-only property*](../fuentes/dart/effective-dart-usage.md)).
- El código cumple *DO format your code using `dart format`* y *DO use curly braces for all flow control statements* ([Style, *DO format your code using `dart format`*](../fuentes/dart/effective-dart-style.md) y [*DO use curly braces for all flow control statements*](../fuentes/dart/effective-dart-style.md)).
- El código cumple *DON'T explicitly initialize variables to `null`*, *DON'T use an explicit default value of `null`*, *DO use adjacent strings to concatenate string literals*, *DON'T use `.length` to see if a collection is empty*, *DO use `whereType()` to filter a collection by type*, *DO use a function declaration to bind a function to a name*, *DON'T create a lambda when a tear-off will do*, *DON'T wrap a field in a getter and setter unnecessarily*, *DON'T use `this.` except to redirect to a named constructor or to avoid shadowing*, *DO use initializing formals when possible*, *DO use `;` instead of `{}` for empty constructor bodies*, *DON'T use `new`* y *DON'T use `const` redundantly* ([Usage, *DON'T explicitly initialize variables to `null`*](../fuentes/dart/effective-dart-usage.md), [*DON'T use an explicit default value of `null`*](../fuentes/dart/effective-dart-usage.md), [*DO use adjacent strings to concatenate string literals*](../fuentes/dart/effective-dart-usage.md), [*DON'T use `.length` to see if a collection is empty*](../fuentes/dart/effective-dart-usage.md), [*DO use `whereType()` to filter a collection by type*](../fuentes/dart/effective-dart-usage.md), [*DO use a function declaration to bind a function to a name*](../fuentes/dart/effective-dart-usage.md), [*DON'T create a lambda when a tear-off will do*](../fuentes/dart/effective-dart-usage.md), [*DON'T wrap a field in a getter and setter unnecessarily*](../fuentes/dart/effective-dart-usage.md), [*DON'T use `this.` except to redirect to a named constructor or to avoid shadowing*](../fuentes/dart/effective-dart-usage.md), [*DO use initializing formals when possible*](../fuentes/dart/effective-dart-usage.md), [*DO use `;` instead of `{}` for empty constructor bodies*](../fuentes/dart/effective-dart-usage.md), [*DON'T use `new`*](../fuentes/dart/effective-dart-usage.md) y [*DON'T use `const` redundantly*](../fuentes/dart/effective-dart-usage.md)).
- Una expresión booleana que no admite `null` no se compara con `true` ni con `false`, y una que lo admite se evalúa con `??` o con `!= null` ([Usage, *DON'T use `true` or `false` in equality operations*](../fuentes/dart/effective-dart-usage.md)).
- Una lista, un mapa o un conjunto se crea con un literal, con `...`, `if` y `for` dentro si hace falta, y no con su constructor sin nombre ni agregando los elementos uno por uno ([Usage, *DO use collection literals when possible*](../fuentes/dart/effective-dart-usage.md)).
- Un iterable se copia con `toList()`, y `List.from()` se usa solo para cambiar el tipo de sus elementos ([Usage, *DON'T use `List.from()` unless you intend to change the type of the result*](../fuentes/dart/effective-dart-usage.md)).
- El tipo de una colección se fija en la operación que ya la transforma, como `List<T>.from()` o `map<T>()`, y no con un `cast()` al final ([Usage, *DON'T use `cast()` when a nearby operation will do*](../fuentes/dart/effective-dart-usage.md)).
- Un campo que no depende de los parámetros del constructor se inicializa en su declaración ([Usage, *DO initialize fields at their declaration when possible*](../fuentes/dart/effective-dart-usage.md)).
- Un campo no es `late` si puede inicializarse en la lista de inicialización del constructor ([Usage, *DON'T use `late` when a constructor initializer list will do*](../fuentes/dart/effective-dart-usage.md)).

## Comentarios

Estándar: [*Documentation*](../fuentes/dart/effective-dart-documentation.md) de Effective Dart.

- Un doc comment no repite lo que dicen la firma ni la clase que lo contiene: dice lo que el lector no sabe ([Documentation, *AVOID redundancy with the surrounding context*](../fuentes/dart/effective-dart-documentation.md)).
- El doc comment de una función o un método cuyo propósito es un efecto empieza con un verbo en tercera persona, como `Connects to the server` ([Documentation, *PREFER starting comments of a function or method with third-person verbs if its main purpose is a side effect*](../fuentes/dart/effective-dart-documentation.md)).
- El de una variable o una propiedad que no es booleana empieza con un sintagma nominal, y el de una booleana, con `Whether`. El de una función que sobre todo devuelve un valor se escribe como el de una propiedad ([Documentation, *PREFER starting a non-boolean variable or property comment with a noun phrase*](../fuentes/dart/effective-dart-documentation.md), [*PREFER starting a boolean variable or property comment with "Whether" followed by a noun or gerund phrase*](../fuentes/dart/effective-dart-documentation.md) y [*PREFER a noun phrase or non-imperative verb phrase for a function or method if returning a value is its primary purpose*](../fuentes/dart/effective-dart-documentation.md)).
- El de una biblioteca o un tipo empieza con un sintagma nominal, que describe una instancia ([Documentation, *PREFER starting library or type comments with noun phrases*](../fuentes/dart/effective-dart-documentation.md)).
- Un doc comment usa poco Markdown y nada de HTML, y sus bloques de código van entre tres acentos graves ([Documentation, *AVOID using markdown excessively*](../fuentes/dart/effective-dart-documentation.md), [*AVOID using HTML for formatting*](../fuentes/dart/effective-dart-documentation.md) y [*PREFER backtick fences for code blocks*](../fuentes/dart/effective-dart-documentation.md)).
- Un comentario es breve, no usa abreviaturas ni siglas que no sean obvias, como `e.g.`, y llama `this` a la instancia del miembro que documenta ([Documentation, *PREFER brevity*](../fuentes/dart/effective-dart-documentation.md), [*AVOID abbreviations and acronyms unless they are obvious*](../fuentes/dart/effective-dart-documentation.md) y [*PREFER using "this" instead of "the" to refer to a member's instance*](../fuentes/dart/effective-dart-documentation.md)).
- Un comentario se escribe como una oración: empieza con mayúscula, salvo que su primera palabra sea un identificador, y termina con punto, también un TODO ([Documentation, *DO format comments like sentences*](../fuentes/dart/effective-dart-documentation.md)).
- Un comentario usa `//`, y `/* */` solo comenta código por un tiempo ([Documentation, *DON'T use block comments for documentation*](../fuentes/dart/effective-dart-documentation.md)).
- Un miembro o un tipo se documenta con `///`, y no con `//` ni con `/** */` ([Documentation, *DO use `///` doc comments to document members and types*](../fuentes/dart/effective-dart-documentation.md)).
- Un doc comment empieza con una oración que lo resume, en su propio párrafo ([Documentation, *DO start doc comments with a single-sentence summary*](../fuentes/dart/effective-dart-documentation.md) y [*DO separate the first sentence of a doc comment into its own paragraph*](../fuentes/dart/effective-dart-documentation.md)).
- De una propiedad con getter y setter se documenta solo uno ([Documentation, *DON'T write documentation for both the getter and setter of a property*](../fuentes/dart/effective-dart-documentation.md)).
- Un doc comment nombra entre corchetes los identificadores que están al alcance, como `[StateError]` o `[Duration.inDays]` ([Documentation, *DO use square brackets in doc comments to refer to in-scope identifiers*](../fuentes/dart/effective-dart-documentation.md)).
- Los parámetros, el retorno y las excepciones se explican en prosa, sin etiquetas como `@param` ([Documentation, *DO use prose to explain parameters, return values, and exceptions*](../fuentes/dart/effective-dart-documentation.md)).
- El doc comment va antes de las anotaciones ([Documentation, *DO put doc comments before metadata annotations*](../fuentes/dart/effective-dart-documentation.md)).

## Tipos

Estándar: [*Design*](../fuentes/dart/effective-dart-design.md) de Effective Dart.

- El analizador activa `strict-casts`, `strict-inference` y `strict-raw-types`.
- El código cumple *AVOID writing incomplete generic types* y *PREFER using function type syntax for parameters* ([Design, *AVOID writing incomplete generic types*](../fuentes/dart/effective-dart-design.md) y [*PREFER using function type syntax for parameters*](../fuentes/dart/effective-dart-design.md)).
- Un tipo de función se anota con su firma, y no con `Function`, salvo el que acepta funciones de firmas distintas ([Design, *PREFER signatures in function type annotations*](../fuentes/dart/effective-dart-design.md)).
- Un tipo de función se escribe en línea, y un `typedef` se define solo para uno largo o que se repite ([Design, *PREFER inline function types over typedefs*](../fuentes/dart/effective-dart-design.md)).
- Lo que acepta cualquier valor es `Object?`, u `Object` si no admite `null`. `dynamic` va solo para desactivar la revisión de tipos, o con una API que ya lo usa, como el JSON ([Design, *AVOID using `dynamic` unless you want to disable static checking*](../fuentes/dart/effective-dart-design.md)).
- El código cumple *DO type annotate variables without initializers*, *DON'T type annotate initializing formals*, *DO annotate with `dynamic` instead of letting inference fail*, *DON'T specify a return type for a setter*, *DON'T use the legacy typedef syntax*, *DON'T redundantly type annotate initialized local variables* y *DON'T annotate inferred parameter types on function expressions* ([Design, *DO type annotate variables without initializers*](../fuentes/dart/effective-dart-design.md), [*DON'T type annotate initializing formals*](../fuentes/dart/effective-dart-design.md), [*DO annotate with `dynamic` instead of letting inference fail*](../fuentes/dart/effective-dart-design.md), [*DON'T specify a return type for a setter*](../fuentes/dart/effective-dart-design.md), [*DON'T use the legacy typedef syntax*](../fuentes/dart/effective-dart-design.md), [*DON'T redundantly type annotate initialized local variables*](../fuentes/dart/effective-dart-design.md) y [*DON'T annotate inferred parameter types on function expressions*](../fuentes/dart/effective-dart-design.md)).
- Un campo o una variable de nivel superior anota su tipo, salvo que su inicializador lo haga obvio, como un literal o la llamada a un constructor ([Design, *DO type annotate fields and top-level variables if the type isn't obvious*](../fuentes/dart/effective-dart-design.md)).
- Una función, un método o un getter que no es local anota su tipo de retorno y los de sus parámetros, también si sobrescribe a otro ([Design, *DO annotate return types on function declarations*](../fuentes/dart/effective-dart-design.md) y [*DO annotate parameter types on function declarations*](../fuentes/dart/effective-dart-design.md)).
- Una invocación genérica escribe sus argumentos de tipo solo si no se infieren ([Design, *DO write type arguments on generic invocations that aren't inferred*](../fuentes/dart/effective-dart-design.md) y [*DON'T write type arguments on generic invocations that are inferred*](../fuentes/dart/effective-dart-design.md)).

## Paquetes

Estándares: de Effective Dart, [*Style*](../fuentes/dart/effective-dart-style.md), [*Usage*](../fuentes/dart/effective-dart-usage.md) y [*Design*](../fuentes/dart/effective-dart-design.md).

- El código cumple *PREFER relative import paths* ([Usage, *PREFER relative import paths*](../fuentes/dart/effective-dart-usage.md)).
- Una declaración que no usa otra biblioteca es privada ([Design, *PREFER making declarations private*](../fuentes/dart/effective-dart-design.md)).
- El código cumple *DO use strings in `part of` directives*, *DON'T import libraries that are inside the `src` directory of another package* y *DON'T allow an import path to reach into or out of `lib`* ([Usage, *DO use strings in `part of` directives*](../fuentes/dart/effective-dart-usage.md), [*DON'T import libraries that are inside the `src` directory of another package*](../fuentes/dart/effective-dart-usage.md) y [*DON'T allow an import path to reach into or out of `lib`*](../fuentes/dart/effective-dart-usage.md)).
- El código cumple *DON'T explicitly name libraries* ([Style, *DON'T explicitly name libraries*](../fuentes/dart/effective-dart-style.md)).
- El código cumple *DO place `dart:` imports before other imports*, *DO place `package:` imports before relative imports*, *DO specify exports in a separate section after all imports* y *DO sort sections alphabetically* ([Style, *DO place `dart:` imports before other imports*](../fuentes/dart/effective-dart-style.md), [*DO place `package:` imports before relative imports*](../fuentes/dart/effective-dart-style.md), [*DO specify exports in a separate section after all imports*](../fuentes/dart/effective-dart-style.md) y [*DO sort sections alphabetically*](../fuentes/dart/effective-dart-style.md)).
- Una línea en blanco separa cada sección de imports y la de los `export` ([Style, *Ordering*](../fuentes/dart/effective-dart-style.md)).

## Nombres

Estándares: de Effective Dart, [*Style*](../fuentes/dart/effective-dart-style.md) y [*Design*](../fuentes/dart/effective-dart-design.md).

- El código cumple *PREFER using `lowerCamelCase` for constant names* ([Style, *PREFER using `lowerCamelCase` for constant names*](../fuentes/dart/effective-dart-style.md)).
- El parámetro que no usa una función anónima y local se llama `_` ([Style, *PREFER using wildcards for unused callback parameters*](../fuentes/dart/effective-dart-style.md)).
- La última palabra de un nombre es el sustantivo que mejor describe la cosa ([Design, *PREFER putting the most descriptive noun last*](../fuentes/dart/effective-dart-design.md)).
- Una propiedad o una variable que no es booleana se nombra con un sintagma nominal, y una booleana, con un verbo que no es imperativo, como `isEnabled`, `hasElements` o `canClose` ([Design, *PREFER a noun phrase for a non-boolean property or variable*](../fuentes/dart/effective-dart-design.md) y [*PREFER a non-imperative verb phrase for a boolean property or variable*](../fuentes/dart/effective-dart-design.md)).
- Una booleana lleva el nombre positivo, como `isEnabled` y no `isDisabled`, salvo que casi todo uso la niegue ([Design, *PREFER the "positive" name for a boolean property or variable*](../fuentes/dart/effective-dart-design.md)).
- Una función o un método cuyo propósito es un efecto se nombra con un verbo imperativo, y uno que sobre todo devuelve un valor, con un sintagma nominal o un verbo que no es imperativo, como `elementAt()` ([Design, *PREFER an imperative verb phrase for a function or method whose main purpose is a side effect*](../fuentes/dart/effective-dart-design.md) y [*PREFER a noun phrase or non-imperative verb phrase for a function or method if returning a value is its primary purpose*](../fuentes/dart/effective-dart-design.md)).
- Ninguna función ni método empieza por `get`: es un getter, o lleva un verbo más preciso, como `fetch` o `calculate` ([Design, *AVOID starting a function or method name with `get`*](../fuentes/dart/effective-dart-design.md)).
- Un método que copia el estado del objeto en uno nuevo se llama `to…()`, y uno que devuelve otra representación del mismo objeto, `as…()` ([Design, *PREFER naming a method `to___()` if it copies the object's state to a new object*](../fuentes/dart/effective-dart-design.md) y [*PREFER naming a method `as___()` if it returns a different representation backed by the original object*](../fuentes/dart/effective-dart-design.md)).
- El nombre de una función no describe sus parámetros, salvo para distinguirla de otra parecida que recibe otros tipos ([Design, *AVOID describing the parameters in the function's or method's name*](../fuentes/dart/effective-dart-design.md)).
- El código cumple *DO name extensions using `UpperCamelCase`*, *DO name import prefixes using `lowercase_with_underscores`*, *DO name other identifiers using `lowerCamelCase`* y *DON'T use a leading underscore for identifiers that aren't private* ([Style, *DO name extensions using `UpperCamelCase`*](../fuentes/dart/effective-dart-style.md), [*DO name import prefixes using `lowercase_with_underscores`*](../fuentes/dart/effective-dart-style.md), [*DO name other identifiers using `lowerCamelCase`*](../fuentes/dart/effective-dart-style.md) y [*DON'T use a leading underscore for identifiers that aren't private*](../fuentes/dart/effective-dart-style.md)).
- Las clases, los enums, los typedefs y los parámetros de tipo se nombran en `UpperCamelCase`, también una clase que se usa como anotación ([Style, *DO name types using `UpperCamelCase`*](../fuentes/dart/effective-dart-style.md)).
- Los paquetes, los directorios y los archivos se nombran en `lowercase_with_underscores` ([Style, *DO name packages, directories, and source files using `lowercase_with_underscores`*](../fuentes/dart/effective-dart-style.md)).
- Una sigla o una abreviatura de más de dos letras se escribe como una palabra, como `Http` o `Uri`. Una de dos letras que en inglés va en mayúsculas queda en mayúsculas, como `ID` o `UI`, y al principio de un nombre en `lowerCamelCase` toda sigla va en minúsculas, como `httpConnection` ([Style, *DO capitalize acronyms and abbreviations longer than two letters like words*](../fuentes/dart/effective-dart-style.md)).
- Un nombre no lleva letras de prefijo, como la `k` de `kDefaultTimeout` ([Style, *DON'T use prefix letters*](../fuentes/dart/effective-dart-style.md)).
- Una misma cosa lleva el mismo nombre en todo el código, y el que ya usan el dominio o las bibliotecas, si existe ([Design, *DO use terms consistently*](../fuentes/dart/effective-dart-design.md)).
- Un parámetro de tipo se llama `E` si es el elemento de una colección, `K` y `V` si son la clave y el valor, `R` si es un tipo de retorno, y `T`, `S` o `U` si su sentido es obvio ([Design, *DO follow existing mnemonic conventions when naming type parameters*](../fuentes/dart/effective-dart-design.md)).

## Clases y funciones

Estándar: [*Design*](../fuentes/dart/effective-dart-design.md) de Effective Dart.

- Un callback es una función, y no una clase abstracta con un solo miembro ([Design, *AVOID defining a one-member abstract class when a simple function will do*](../fuentes/dart/effective-dart-design.md)).
- Una clase no tiene solo miembros estáticos, salvo la que agrupa constantes: lo que no pertenece a una clase va en el nivel superior ([Design, *AVOID defining a class that contains only static members*](../fuentes/dart/effective-dart-design.md)).
- Una clase no extiende otra que no está pensada para extenderse, ni implementa otra que no está pensada como interfaz ([Design, *AVOID extending a class that isn't intended to be subclassed*](../fuentes/dart/effective-dart-design.md) y [*AVOID implementing a class that isn't intended to be an interface*](../fuentes/dart/effective-dart-design.md)).
- Un tipo es un `mixin` o una `class`, y no una `mixin class` ([Design, *PREFER defining a pure `mixin` or pure `class` to a `mixin class`*](../fuentes/dart/effective-dart-design.md)).
- Un campo o una variable de nivel superior que no cambia es `final` ([Design, *PREFER making fields and top-level variables `final`*](../fuentes/dart/effective-dart-design.md)).
- Un método no simula una sobrecarga con pruebas de tipo en ejecución: cada operación tiene su método, salvo que quien llama no sepa qué tipo tiene ([Design, *AVOID using runtime type tests to fake overloading*](../fuentes/dart/effective-dart-design.md)).
- Un campo `late final` sin inicializador no es público ([Design, *AVOID public `late final` fields without initializers*](../fuentes/dart/effective-dart-design.md)).
- Un `Future`, un `Stream` o una colección que se devuelven no son nullables: la falta de datos es una colección vacía, un futuro de un tipo nullable o un stream sin eventos, salvo que `null` signifique otra cosa ([Design, *AVOID returning nullable `Future`, `Stream`, and collection types*](../fuentes/dart/effective-dart-design.md)).
- El código cumple *AVOID returning `this` from methods just to enable a fluent interface* y *AVOID positional boolean parameters* ([Design, *AVOID returning `this` from methods just to enable a fluent interface*](../fuentes/dart/effective-dart-design.md) y [*AVOID positional boolean parameters*](../fuentes/dart/effective-dart-design.md)).
- Si quien llama puede querer omitir un parámetro opcional y pasar uno posterior, los parámetros son nombrados, y no posicionales ([Design, *AVOID optional positional parameters if the user may want to omit earlier parameters*](../fuentes/dart/effective-dart-design.md)).
- Un parámetro que quien llama puede omitir es opcional, y no uno obligatorio que recibe un valor especial, como `null` o una cadena vacía ([Design, *AVOID mandatory parameters that accept a special "no argument" value*](../fuentes/dart/effective-dart-design.md)).
- Una clase mutable no define `==` ni `hashCode` ([Design, *AVOID defining custom equality for mutable classes*](../fuentes/dart/effective-dart-design.md)).
- El código cumple *DO override `hashCode` if you override `==`*, *DON'T define a setter without a corresponding getter* y *DON'T make the parameter to `==` nullable* ([Design, *DO override `hashCode` if you override `==`*](../fuentes/dart/effective-dart-design.md), [*DON'T define a setter without a corresponding getter*](../fuentes/dart/effective-dart-design.md) y [*DON'T make the parameter to `==` nullable*](../fuentes/dart/effective-dart-design.md)).
- Una clase que no está pensada para extenderse fuera de su biblioteca lo declara con `final`, `interface` o `sealed`, y una que no está pensada para implementarse, con `final`, `base` o `sealed` ([Design, *DO use class modifiers to control if your class can be extended*](../fuentes/dart/effective-dart-design.md) y [*DO use class modifiers to control if your class can be an interface*](../fuentes/dart/effective-dart-design.md)).
- Una operación sin argumentos ni efectos visibles, idempotente, cuyo resultado importa más que el trabajo y que no expone todo el estado del objeto es un getter ([Design, *DO use getters for operations that conceptually access properties*](../fuentes/dart/effective-dart-design.md)).
- Una operación que recibe un solo argumento, no devuelve nada, cambia el estado del objeto y es idempotente es un setter ([Design, *DO use setters for operations that conceptually change properties*](../fuentes/dart/effective-dart-design.md)).
- Un rango se recibe con un inicio inclusivo y un final exclusivo ([Design, *DO use inclusive start and exclusive end parameters to accept a range*](../fuentes/dart/effective-dart-design.md)).
- `==` es reflexivo, simétrico y transitivo ([Design, *DO make your `==` operator obey the mathematical rules of equality*](../fuentes/dart/effective-dart-design.md)).

## Async

Estándares: de Effective Dart, [*Usage*](../fuentes/dart/effective-dart-usage.md) y [*Design*](../fuentes/dart/effective-dart-design.md).

- Lo asíncrono se escribe con `async` y `await`, y no encadenando futuros ([Usage, *PREFER async/await over using raw futures*](../fuentes/dart/effective-dart-usage.md)).
- `Completer` se usa solo en una primitiva asíncrona nueva o para adaptar código asíncrono que no usa futuros ([Usage, *AVOID using Completer directly*](../fuentes/dart/effective-dart-usage.md)).
- `FutureOr<T>` no es el tipo de retorno de una función: va solo en una posición contravariante, como un parámetro o el retorno de un callback que se recibe ([Design, *AVOID using `FutureOr<T>` as a return type*](../fuentes/dart/effective-dart-design.md)).
- Una función es `async` solo si usa `await`, si devuelve un error con `throw` o si devuelve un valor que hay que envolver en un futuro ([Usage, *DON'T use `async` when it has no useful effect*](../fuentes/dart/effective-dart-usage.md)).
- Un `FutureOr<T>` cuyo `T` puede ser `Object` se distingue con `is Future<T>`, y no con `is T` ([Usage, *DO test for `Future<T>` when disambiguating a `FutureOr<T>` whose type argument could be `Object`*](../fuentes/dart/effective-dart-usage.md)).
- Un miembro asíncrono que no produce un valor devuelve `Future<void>`, o `void` si nadie necesita esperarlo ni manejar su fallo ([Design, *DO use `Future<void>` as the return type of asynchronous members that do not produce values*](../fuentes/dart/effective-dart-design.md)).

## Excepciones

Estándar: [*Usage*](../fuentes/dart/effective-dart-usage.md) de Effective Dart.

- Todo `catch` lleva `on`, salvo uno que pasa lo que atrapa con `rethrow`, `Completer.completeError`, `Future.error` o `FlutterError.reportError`: así no se traga nada.
- El `on` de un `catch` nombra los tipos de los fallos que maneja o, en el código que aísla a la app de cualquier fallo de ejecución, `Exception` ([Usage, *AVOID catches without `on` clauses*](../fuentes/dart/effective-dart-usage.md)).
- El código cumple *DO use `rethrow` to rethrow a caught exception* y *DON'T explicitly catch `Error` or types that implement it* ([Usage, *DO use `rethrow` to rethrow a caught exception*](../fuentes/dart/effective-dart-usage.md) y [*DON'T explicitly catch `Error` or types that implement it*](../fuentes/dart/effective-dart-usage.md)).
- Un `catch` que atrapa cualquier `Exception` hace algo con lo que atrapa: lo registra, lo muestra o lo relanza ([Usage, *DON'T discard errors from catches without `on` clauses*](../fuentes/dart/effective-dart-usage.md)).
- Un `Error` se lanza solo ante un error de programación, y un fallo de ejecución lanza una `Exception` u otro tipo ([Usage, *DO throw objects that implement `Error` only for programmatic errors*](../fuentes/dart/effective-dart-usage.md)).

## Arquitectura

Estándares: de Flutter, [*Common architecture concepts*](../fuentes/flutter/app-architecture-concepts.md), [*Guide to app architecture*](../fuentes/flutter/app-architecture-guide.md) y las [recomendaciones de arquitectura](../fuentes/flutter/architecture-recommendations.yml).

- Los ViewModels son `AsyncNotifier` o `Notifier` de Riverpod: un provider que falta no compila, asignar `state` ya avisa a la vista, y `AsyncValue` obliga a tratar la carga y el error.
- Las dependencias llegan con los providers de Riverpod. Un repositorio es un provider con `keepAlive: true`: es la única fuente de su tipo de dato, y no lo pierde al cerrarse una pantalla.
- Un Command es una `Mutation` de Riverpod, `static final` en su ViewModel: la vista la corre con `run`, que llama a un método del ViewModel, y muestra su estado con `ref.watch`.
- Un modelo de freezed de `domain/models/` es una `sealed class`: así no se extiende ni se implementa fuera de su biblioteca.
- Los modelos inmutables se generan con freezed ([recomendaciones, *Use freezed or built_value to generate immutable data models.*](../fuentes/flutter/architecture-recommendations.yml)).
- Las acciones del usuario llegan al ViewModel por Commands: estandarizan cómo la UI le manda los eventos a la capa de datos ([recomendaciones, *Use `Commands` to handle events from user interaction.*](../fuentes/flutter/architecture-recommendations.yml)).
- La navegación usa go_router ([recomendaciones, *app-structure*](../fuentes/flutter/architecture-recommendations.yml)).
- Cada clase lleva en su nombre el componente que representa, como `HomeViewModel`, `HomeScreen`, `UserRepository` o `ClientApiService`, y cada carpeta, el de los componentes que guarda. Los widgets compartidos van en `ui/core/` ([recomendaciones, *Use standardized naming conventions for classes, files and directories.*](../fuentes/flutter/architecture-recommendations.yml)).
- Las dependencias llegan por inyección, y ningún objeto es accesible de forma global ([recomendaciones, *Use dependency injection.*](../fuentes/flutter/architecture-recommendations.yml)).
- La app tiene una capa de datos, que expone los datos y tiene casi toda la lógica de negocio, y una de UI, que los muestra y recibe las acciones del usuario, con la lógica de UI y los widgets en clases separadas ([recomendaciones, *Use clearly defined data and UI layers.*](../fuentes/flutter/architecture-recommendations.yml)).
- La capa de datos se divide en repositorios y servicios ([recomendaciones, *Use the repository pattern in the data layer.*](../fuentes/flutter/architecture-recommendations.yml)).
- La capa de UI se divide en vistas, que son widgets, y ViewModels ([recomendaciones, *Use ViewModels and Views in the UI layer. (MVVM)*](../fuentes/flutter/architecture-recommendations.yml)).
- La única lógica de un widget son los `if` que muestran u ocultan algo según un flag o un campo nullable del ViewModel, la animación, el layout según el dispositivo y la navegación simple: lo demás es un método del ViewModel ([recomendaciones, *Do not put logic in widgets.*](../fuentes/flutter/architecture-recommendations.yml)).
- Los datos van solo de la capa de datos a la de UI, y las interacciones, de la UI a la capa de datos, que las procesa ([recomendaciones, *Use unidirectional data flow.*](../fuentes/flutter/architecture-recommendations.yml)).
- Los modelos de datos son inmutables ([recomendaciones, *Use immutable data models.*](../fuentes/flutter/architecture-recommendations.yml)).
- Cada repositorio es una clase abstracta ([recomendaciones, *Use abstract repository classes*](../fuentes/flutter/architecture-recommendations.yml)).
- Hay un repositorio por tipo de dato, y es la única clase que lo modifica ([Common architecture concepts, *Single source of truth*](../fuentes/flutter/app-architecture-concepts.md)).
- Un ViewModel recibe solo fuentes de datos, como repositorios, y expone solo datos listos para la vista y los Commands que la vista ejecuta ante una acción del usuario ([Common architecture concepts, *Extensibility*](../fuentes/flutter/app-architecture-concepts.md)).
- Cada vista tiene un ViewModel, y cada ViewModel, una vista ([Guide to app architecture, *UI layer*](../fuentes/flutter/app-architecture-guide.md)).
- Una vista recibe del ViewModel todos los datos que muestra ([Guide to app architecture, *Views*](../fuentes/flutter/app-architecture-guide.md)).
- Un repositorio no conoce a otro: los datos de dos repositorios se combinan en el ViewModel ([Guide to app architecture, *Repositories*](../fuentes/flutter/app-architecture-guide.md)).
- El estado que comparten varios ViewModels durante la sesión, como la sesión del usuario, vive en un repositorio ([Guide to app architecture, *Managing app-wide session state*](../fuentes/flutter/app-architecture-guide.md)).
- Un servicio envuelve una fuente de datos externa, como la API o una API de la plataforma, devuelve un `Future` o un `Stream` y no guarda estado. Hay un servicio por fuente de datos ([Guide to app architecture, *Services*](../fuentes/flutter/app-architecture-guide.md)).

## Estado

Estándares: de Riverpod, [*DO/DON'T*](../fuentes/riverpod/do_dont.mdx), [*Providers*](../fuentes/riverpod/providers.mdx), [*Refs*](../fuentes/riverpod/refs.mdx), [*Consumers*](../fuentes/riverpod/consumers.mdx), [*Automatic disposal*](../fuentes/riverpod/auto_dispose.mdx), [*ProviderContainers/ProviderScopes*](../fuentes/riverpod/containers.mdx) y [*About code generation*](../fuentes/riverpod/about_code_generation.mdx).

- El analizador corre riverpod_lint, que `analysis_options.yaml` declara como plugin.
- El `ProviderScope` de la app y el de cada prueba llevan `retry: (_, _) => null`: Riverpod reintenta por defecto toda excepción de un provider, hasta 10 veces, y [transversal.md](transversal.md#reintentos) solo deja reintentar una petición idempotente ante un fallo de red, un 502, un 503 o un 504. [Riverpod 3.5.0](https://raw.githubusercontent.com/rrousselGit/riverpod/flutter_riverpod-v3.5.0/website/docs/concepts2/retry.mdx)
- Los providers se declaran con `@riverpod`, de riverpod_generator: la app ya genera código con freezed y json_serializable ([About code generation, *Should I use code generation?*](../fuentes/riverpod/about_code_generation.mdx)).
- Un widget que lee providers es un `ConsumerWidget`, o un `ConsumerStatefulWidget` si necesita un `State` ([Consumers, *Which one to use?*](../fuentes/riverpod/consumers.mdx)).
- Un provider se inicializa solo: ningún widget lo inicializa ([DO/DON'T, *AVOID initializing providers in a widget*](../fuentes/riverpod/do_dont.mdx)).
- El estado efímero, como el elemento seleccionado, un formulario, una animación o un controlador como `TextEditingController`, no va en un provider ([DO/DON'T, *AVOID using providers for Ephemeral state.*](../fuentes/riverpod/do_dont.mdx)).
- `ref.watch`, `ref.read` y `ref.listen` reciben un provider que se conoce al compilar, nunca uno que llega por parámetro ([DO/DON'T, *PREFER ref.watch/read/listen (and similar APIs) with statically known providers*](../fuentes/riverpod/do_dont.mdx)).
- Un provider es una variable final de nivel superior, nunca un campo de una clase ([DO/DON'T, *AVOID dynamically creating providers*](../fuentes/riverpod/do_dont.mdx)).
- Un provider con parámetros no lleva `keepAlive: true`: crearía un estado por cada combinación de parámetros ([Automatic disposal, *Enabling/disabling automatic disposal*](../fuentes/riverpod/auto_dispose.mdx)).
- Un provider representa una lectura: una escritura, como enviar un formulario, no va en la inicialización de un provider ([DO/DON'T, *DON'T perform side effects during the initialization of a provider*](../fuentes/riverpod/do_dont.mdx)).
- Un Notifier no tiene constructor: su lógica va en `build`, que nadie llama directamente ([Providers, *Creating a provider*](../fuentes/riverpod/providers.mdx)).
- `ref.read` se usa en respuesta a una acción del usuario, y nunca en lugar de `ref.watch` para reconstruir menos: para eso está `select` ([Refs, *Interacting with the provider's state inside user interactions*](../fuentes/riverpod/refs.mdx)).
- Fuera de `build`, un widget escucha un provider con `listenManual`, y no con `listen` ([Refs, *Ref.listen*](../fuentes/riverpod/refs.mdx)).
- El callback de `ref.onDispose` no causa efectos ni modifica providers ([Automatic disposal, *Reacting to state disposal*](../fuentes/riverpod/auto_dispose.mdx)).
- La app arranca con un `ProviderScope` en la raíz, y no usa `ProviderContainer` directamente ([ProviderContainers/ProviderScopes, *Using a ProviderScope for Flutter applications*](../fuentes/riverpod/containers.mdx)), salvo en un punto de entrada que puede correr sin interfaz, como el que recibe un push: ahí no hay un árbol de widgets donde poner un `ProviderScope`.
- Un punto de entrada que puede correr sin interfaz crea un solo `ProviderContainer`, con el `retry` y los `overrides` de la app. Si después muestra la interfaz, la raíz lo recibe con `UncontrolledProviderScope`, en lugar de un `ProviderScope`.

## Accesibilidad

Contrato: [transversal.md](transversal.md#accesibilidad).

- Cada pantalla tiene una prueba de widget con `androidTapTargetGuideline`, `labeledTapTargetGuideline` y una subclase de `MinimumTextContrastGuideline` cuyo `targetContrastRatio` devuelve 4.5: `textContrastGuideline` acepta 3:1 en el texto grande, y la subclase conserva su exención del texto de un componente inactivo. La guía de iOS pide 44 × 44, menos que la de Android. [Flutter 3.50.1](https://raw.githubusercontent.com/flutter/flutter/3.50.1/packages/flutter_test/lib/src/accessibility.dart)

## Almacenamiento

- El token de refresco que pide [autenticacion.md](autenticacion.md#sesión) va en flutter_secure_storage.
- flutter_secure_storage usa `AndroidOptions()`, sin biometría.
- La copia de seguridad de Android excluye `FlutterSecureStorage.xml` y `FlutterSecureKeyStorage.xml`, las preferencias de flutter_secure_storage: `data_extraction_rules.xml` las saca de la copia en la nube y de la transferencia entre dispositivos, y `backup_rules.xml`, de la copia de un dispositivo con la API 30 o menor. Restauradas en otro dispositivo, su clave no se puede recuperar. [flutter_secure_storage 11.2.0](https://raw.githubusercontent.com/juliansteenbakker/flutter_secure_storage/flutter_secure_storage-v11.2.0/flutter_secure_storage/android/src/main/java/com/it_nomads/fluttersecurestorage/FlutterSecureStorageConfig.java)
- Las preferencias usan `SharedPreferencesAsync`.
- shared_preferences no guarda datos críticos: no garantiza que una escritura llegue al disco. [shared_preferences 2.5.6](https://raw.githubusercontent.com/flutter/packages/shared_preferences-v2.5.6/packages/shared_preferences/shared_preferences/README.md)

## Código de autorización

Contrato: [autenticacion.md](autenticacion.md#código-de-autorización).

- En escritorio, la app hace el flujo con `AuthorizationCodeGrant`, de oauth2, que manda el `code_challenge` con `S256`.
- En escritorio, la app recibe el retorno en un `HttpServer` de `dart:io`, abierto en `InternetAddress.loopbackIPv4` con el puerto 0, y lo cierra al recibir la respuesta. Abre la petición con `launchUrl`, de url_launcher, en `LaunchMode.externalApplication`.
- En la web, la app abre el endpoint del servidor que empieza el flujo con `window.location.assign()`, de package:web, en su misma pestaña. No canjea el código ni guarda tokens: sus peticiones llevan la cookie, y ante un 401 vuelve a entrar.

## Código por SMS

Contrato: [autenticacion.md](autenticacion.md#código-por-sms).

- El campo del código es `TextFieldPinAutoFill`: lleva una `InputDecoration`, y se ve como los demás campos del tema.
- En iOS, `TextFieldPinAutoFill` lleva `AutofillHints.oneTimeCode`, e iOS ofrece el código sobre el teclado. `ios/Runner/Runner.entitlements` declara el host del SMS en `com.apple.developer.associated-domains`. [sms_autofill 2.6.1](https://pub.dev/api/archives/sms_autofill-2.6.1.tar.gz)

## Códigos de barras

Contrato: [transversal.md](transversal.md#recursos-de-terceros).

- En Android, el modelo de ML Kit va dentro de la app, como mobile_scanner lo trae por defecto: con `dev.steenbakker.mobile_scanner.useUnbundled=true`, Google Play Services lo descarga al usarse. [mobile_scanner 7.5.1](https://pub.dev/packages/mobile_scanner/versions/7.5.1)
- En la web, la app llama a `MobileScannerPlatform.instance.setBarcodeLibraryScriptUrl('zxing-wasm/reader.js')` antes de abrir el primer escáner: en un navegador sin `BarcodeDetector`, mobile_scanner carga zxing-wasm de jsDelivr, y zxing-wasm su `.wasm`. `scripts/pwa.py` copia los dos a `zxing-wasm/` de la PWA, con la versión que fija mobile_scanner, y apunta el `.wasm` al lado del script ([comprobaciones/flutter.md](../comprobaciones/flutter.md)). [mobile_scanner 7.5.1](https://raw.githubusercontent.com/juliansteenbakker/mobile_scanner/v7.5.1/lib/src/web/zxing_wasm/zxing_wasm_barcode_reader.dart)

## Contraseñas

Contrato: [autenticacion.md](autenticacion.md#contraseñas).

- Los campos para entrar y para elegir una contraseña van en un `AutofillGroup`, y los gestores de contraseñas los completan por sus `autofillHints`: al entrar, `AutofillHints.username` en el del correo o el teléfono y `AutofillHints.password` en el de la contraseña, y al elegir una contraseña, `AutofillHints.newPassword`. [Flutter 3.50.1](https://github.com/flutter/flutter/blob/3.50.1/packages/flutter/lib/src/widgets/autofill.dart)

## Errores

Contrato: [transversal.md](transversal.md#errores).

- El `http.Client` de la app convierte una respuesta que no es 2xx en la excepción tipada del sobre antes de devolverla: el cliente que genera swagger_parser falla ante una respuesta sin problem+json y ante un problem+json sin un miembro obligatorio o con un miembro de otro tipo, que el cliente toma como `about:blank` o ignora. [swagger_parser 2.4.0](https://raw.githubusercontent.com/Carapacik/swagger_parser/2.4.0/swagger_parser/lib/src/dart/dart_package_http_builder.dart)

## Fechas

Contrato: [transversal.md](transversal.md#fechas).

- Un `DateTime` que va al servidor está en UTC: `toIso8601String()` escribe una hora local sin su desfase. [Dart 3.14.0](https://raw.githubusercontent.com/dart-lang/sdk/3.14.0/sdk/lib/core/date_time.dart)
- La zona horaria del dispositivo, que viaja con su nombre IANA, es `identifier` de `FlutterTimezone.getLocalTimezone()`, de flutter_timezone: `DateTime.timeZoneName` da lo que dice el sistema, una abreviatura como `CST` o un nombre como `Pacific Standard Time`, que no son nombres de la base IANA. [Dart 3.14.0](https://raw.githubusercontent.com/dart-lang/sdk/3.14.0/sdk/lib/core/date_time.dart)

## Idiomas

Contrato: [transversal.md](transversal.md#idiomas).

- Lo que genera `gen-l10n`, `lib/l10n/app_localizations*.dart`, no se versiona.
- Los textos van en archivos ARB de `lib/l10n/`, y la plantilla es `app_es.arb`, la del idioma base: `l10n.yaml` lleva `template-arb-file: app_es.arb`.
- `localizationsDelegates` de `MaterialApp` lleva `AppLocalizations.delegate` y los de `GlobalMaterialLocalizations.delegates`, de material_ui, y no `AppLocalizations.localizationsDelegates`: con la lista que genera `gen-l10n`, la de flutter_localizations, un widget de material_ui no encuentra sus textos en español y falla. [material_ui 1.11.1](https://raw.githubusercontent.com/flutter/packages/material_ui-v1.11.1/packages/material_ui/README.md)
- Un `Locale` se crea con `Locale.fromSubtags`, que admite el script.
- El usuario elige el idioma de la app en los ajustes del sistema, y Flutter lo recibe como el de la configuración de la app. [Flutter 3.50.1](https://raw.githubusercontent.com/flutter/flutter/3.50.1/engine/src/flutter/shell/platform/android/io/flutter/plugin/localization/LocalizationPlugin.java)
- En Android, `res/xml/locales_config.xml` lista los idiomas de los ARB, y el manifiesto lo declara en `android:localeConfig`. Va escrito a mano: AGP arma el suyo con las carpetas `res/values-<idioma>/`, y los textos de la app están en los ARB. [Per-app language preferences](https://developer.android.com/guide/topics/resources/app-languages)
- En iOS, el proyecto de Xcode declara en *Localizations* los idiomas de los ARB: la App Store los toma de ahí. [Internationalizing Flutter apps](https://raw.githubusercontent.com/flutter/website/5aa5d3cfa2c41558b22516125c73d7a5efc4ce15/sites/docs/src/content/ui/internationalization/index.md)
- `Accept-Language` lleva el idioma con que la app muestra sus textos, el que `MaterialApp` resuelve entre sus `supportedLocales`, y lo pone el `http.Client` de la app.

## Llamadas de voz y video

Contrato: [transversal.md](transversal.md#llamadas-de-voz-y-video).

- Las llamadas usan el `RTCPeerConnection` y el `getUserMedia` de flutter_webrtc.

## Mapas

Contrato: [transversal.md](transversal.md#mapas).

- Los recorridos, los marcadores y las geocercas son capas de MapLibre, no widgets encima del mapa: la cámara le llega a Flutter como un mensaje de MapLibre, y lo que Flutter dibuja atado a ella se atrasa mientras dura el gesto.
- `MapLibreMap` lleva `attributionEnabled: false`, y la app muestra la atribución de la configuración.

## OpenAPI y clientes

Estándar: la [especificación OpenAPI 3.1](../fuentes/openapi/openapi-3.1.2.md).

Contrato: [transversal.md](transversal.md#openapi-y-clientes).

- swagger_parser genera los modelos del cable y el cliente de la API desde `../server/openapi.json`, en `lib/data/services/api/`. `swagger_parser.yaml` lleva en `generation` `serializer: freezed`, `http_client: http` y `response_mode: all_statuses`: con el modo por defecto, el cliente acepta de los 2xx con cuerpo solo el más bajo, y lanza `ClientException` ante el 201 de un `PUT` que crea ([transversal.md](transversal.md#reintentos)). [swagger_parser 2.4.0](https://raw.githubusercontent.com/Carapacik/swagger_parser/2.4.0/swagger_parser/lib/src/dart/dart_client_mapper.dart)
- La dirección del servidor llega por `--dart-define=API_BASE_URL`, y es su origen, sin ruta: `https://<dominio>`. Las rutas del OpenAPI ya empiezan por `/api` ([fastapi.md](fastapi.md)), y el cliente generado las agrega a esa dirección sin resolverlas ([OpenAPI, *Paths Object*](../fuentes/openapi/openapi-3.1.2.md)): con `/api` en la base, cada petición iría a `/api/api/...` y recibiría un 404. La app no arranca sin la dirección, ni con una que lleva ruta, consulta o fragmento, o no es `http` ni `https`.
- Quien llama al cliente generado toma el valor de cada variante 2xx del resultado, y trata cualquier otra variante como un error de programación: el `http.Client` de la app ya lanzó esa respuesta como la excepción tipada del sobre.

## Paginación

Contrato: [transversal.md](transversal.md#paginación).

- El ViewModel de una lista que se recorre con `nextPageToken` guarda en su estado los elementos cargados y el `nextPageToken`, y carga la página siguiente con un método.

## Pagos

Contrato: [transversal.md](transversal.md#pagos).

- Con Stripe, la hoja de pago es `PaymentSheet` de `flutter_stripe`.

## Passkeys

Contrato: [autenticacion.md](autenticacion.md#passkeys).

- En el teléfono, en Windows y en macOS, la app usa la passkey con `getPasskey` y `createPasskey` del plugin `passkey`, que la plantilla copia en `packages/passkey/src/flutter/flet_passkey/passkey/` y la app declara como dependencia por `path`: Flutter no tiene una API oficial de passkeys.
- En Android, `minSdk` no baja de 28, el del plugin.
- En iOS, la versión mínima de la app no baja de 16, y en macOS, de 13, las del plugin: son las primeras que sincronizan las passkeys. [Apple](https://support.apple.com/guide/iphone/passkeys-passwords-devices-iph82d6721b2/16.0/ios/16.0)
- En iOS, `ios/Runner/Runner.entitlements` declara `webcredentials:<dominio>` en `com.apple.developer.associated-domains`.
- En macOS, `macos/Runner/Release.entitlements` y `DebugProfile.entitlements` declaran `webcredentials:<dominio>` en `com.apple.developer.associated-domains`.

## PDF

Contrato: [transversal.md](transversal.md#recursos-de-terceros).

- printing va en la 5.16.0, y no en la 6.0.0: la 6.0.0 pide material_ui ^1.13.0, y [stack.md](../stack.md#flutter) fija la 1.11.1.
- En la web, `Printing.info()` y `Printing.raster()` cargan pdf.js de unpkg.com, y `Printing.layoutPdf()` no: una app que los usa pone una copia de pdf.js en la PWA y la nombra en la variable `dartPdfJsBaseUrl` de `window`. [printing 5.16.0](https://raw.githubusercontent.com/DavBfr/dart_pdf/printing-5.16.0/printing/lib/printing_web.dart)

## Push

Contrato: [transversal.md](transversal.md#push).

- La app pide el permiso de notificaciones con `requestPermission()`, de firebase_messaging, después de una acción del usuario que deja claro para qué sirven, y no al arrancar.
- Cada tipo de notificación tiene su canal, que crea al arrancar la `Application` de la app, en Kotlin, con `NotificationManager.createNotificationChannel()`: volver a crear un canal con los mismos valores no cambia nada, y la `Application` arranca también cuando el proceso lo levanta un mensaje de FCM. [Create and manage notification channels](https://developer.android.com/develop/ui/views/notifications/channels)
- El manifiesto declara `com.google.firebase.messaging.default_notification_channel_id`: FCM manda a ese canal el mensaje que no nombra uno. [Firebase Cloud Messaging](https://firebase.google.com/docs/cloud-messaging/android/client)

## Red

- La app tiene un solo `http.Client`, una subclase de `BaseClient` en un provider con `keepAlive: true`, que reciben el cliente generado y los demás servicios: reutiliza las conexiones, y cada cabecera y cada respuesta de error se tratan en un solo lugar.

## Reintentos

Contrato: [transversal.md](transversal.md#reintentos).

- Los reintentos los hace un `RetryClient`, de package:http, por el que el `http.Client` de la app pasa solo las peticiones idempotentes, con `when` en un 502, un 503 o un 504, `whenError` en una `ClientException` y `delay` exponencial con jitter: por defecto reintenta solo un 503, nunca un fallo de red, y sin jitter. [http 1.6.0](https://pub.dev/documentation/http/1.6.0/retry/RetryClient-class.html)

## Sesión

Contrato: [autenticacion.md](autenticacion.md#sesión).

- El `http.Client` de la app pone el token de acceso en `Authorization` y hace el refresco ante un 401, con un solo `Future` de refresco en curso, que esperan las peticiones que reciben un 401 mientras tanto.

## Tema

Contrato: [transversal.md](transversal.md#tema).

- Los widgets y el tema de Material son los de material_ui, y no los de `package:flutter/material.dart`.
- `theme` usa el esquema del `ColorTheme` elegido, generado en `ui/core/themes/colors.dart`: `light`, o `dark` si el producto solo tiene ese modo. Con los dos modos, `darkTheme` usa `dark` y `themeMode` sale de la elección del usuario. Las elecciones se guardan con `SharedPreferencesAsync`: `ColorTheme.initial` y `ThemeMode.system` mientras no elija otras.
- Con custom colors, el `extensions` de cada `ThemeData` lleva el `CustomColors` de su modo, `lightCustom` o `darkCustom`.
- Los tamaños van en `ui/core/themes/`, sin tamaños literales fuera de él.

## Verificación

Contrato: [fastapi.md](fastapi.md#verificación).

Opcional: la lleva, en Android y en iOS, la app donde una persona verifica su identidad, o el paquete de `packages/` que comparten las apps: el que tiene `lib/config/verified.dart` ([ADR-0353](../adr/0353-la-verificacion-de-identidad-es-un-modulo-comun-y-cada-producto-declara-lo-suyo-en-verified-py.md)).

- La foto se toma dentro de la app, con camera, y no con image_picker: la pantalla lleva un marco sobre el documento o la cara, y elige la cámara.
- La cámara es `CameraService`, que abre la principal de cada lado: la gran angular ve borroso de cerca en muchos teléfonos. Borra de la caché la foto que deja el plugin.
- `ViewfinderController` abre la cámara con la pantalla, la apaga mientras la app no se ve y dice en `trouble` por qué no abre. La pantalla dibuja cada `trouble` con un texto que dice qué hacer y un botón que llama a `open()`.
- La foto es lo que muestra el recuadro, sin espejo: `croppedPhoto` la recorta a la proporción del recuadro, y guarda hasta 2000 px por lado, en JPEG y sin sus metadatos.
- La persona ve la foto y la acepta antes de mandarla, y las manda todas juntas a revisión.
- El repositorio completa `lib/config/verified.dart`, con la versión de su aviso de privacidad en `noticeVersion` y cómo se toma cada foto en `shotOf`; `verification_providers.dart`, con el `http.Client` de su sesión; y `verification_texts.dart`, con el texto de cada documento, de cada foto y de cada país. El `verified.dart` de la plantilla es un ejemplo: un repositorio no lo deja igual.
- El manifiesto de Android quita con `tools:node="remove"` los permisos que declara camera y la app no usa: `READ_EXTERNAL_STORAGE`, y `RECORD_AUDIO` si la app no hace [videollamadas](#videollamada). [camera_android_camerax 0.7.6+5](https://pub.dev/packages/camera_android_camerax/versions/0.7.6+5)
- En iOS, `ios/Runner/Info.plist` lleva `NSCameraUsageDescription` y `NSMicrophoneUsageDescription`, los dos que pide camera. [camera 0.12.2](https://pub.dev/packages/camera/versions/0.12.2)

Plantilla: de [plantilla/verification/flutter/](../plantilla/verification/flutter/), se copian sin editar, en `lib/`, `data/repositories/verification_repository.dart`, `data/services/camera_service.dart`, `data/services/photo_editor.dart`, `domain/models/shot.dart`, `domain/models/verifications.dart`, `ui/verification/viewfinder_controller.dart` y los tres ViewModels de `ui/verification/view_models/`. Lo demás es punto de partida: las pantallas, sus rutas en `routing/verification_routes.dart`, los textos, que se suman a `app_es.arb`, y las pruebas. Lo de `ui/core/` y el `AppHttpClient` los reemplaza por los suyos una app que ya los tiene. `pubspec.yaml` agrega camera, image, uuid, url_launcher y package_info_plus, y en `dev_dependencies`, camera_platform_interface y plugin_platform_interface.

## Versión mínima de cliente

Contrato: [transversal.md](transversal.md#versión-mínima-de-cliente).

- El `http.Client` de la app pone el `User-Agent` de pieza en cada petición: sin él, `dart:io` manda `Dart/<versión> (dart:io)`. [Dart 3.14.0](https://raw.githubusercontent.com/dart-lang/sdk/3.14.0/sdk/lib/_http/http.dart)
- La versión del `User-Agent` sale de `PackageInfo.fromPlatform()`, de package_info_plus: la versión vive solo en `pubspec.yaml`.

## Videollamada

Contrato: [fastapi.md](fastapi.md#videollamada).

Opcional: la lleva, en Android y en iOS, la app donde una persona llama a un operador, o el paquete de `packages/` que comparten las apps: el que tiene `lib/ui/call/video_call_controller.dart` ([ADR-0361](../adr/0361-la-videollamada-es-un-modulo-comun-que-no-sabe-para-que-se-llama.md)). El operador atiende en el [panel](sveltekit.md#videollamada).

- La llamada es `VideoCallController`, que hace lo mismo que `VideoCall` de la web para el lado de la persona: vuelve sola de cada corte, cede ante la oferta del operador y limita su video a 500 kbps. Dice en `status` cómo va o por qué no abre la cámara, y la pantalla dibuja cada uno con un texto que dice qué hacer.
- La persona llama en `/call/{motivo}/{asunto}`. El repositorio completa `lib/ui/call/widgets/call_reasons.dart` con el texto y el horario de cada motivo de `calling.py`, y con el widget que toma la foto que pide el operador, si el motivo la tiene.
- `RtcService` envuelve flutter_webrtc. Pide el tamaño de la cámara con números: en Android, el plugin no lee uno que llega como `{'ideal': 640}`, y abre la cámara a 1280 × 720. [Comprobado](../comprobaciones/flutter.md)
- La cámara se apaga mientras la app no se ve, y vuelve con ella en la misma llamada. Mientras tanto el operador ve negro, y no la última imagen. El sonido sigue. La llamada no usa un servicio en primer plano.
- Durante la llamada la pantalla no se apaga, con wakelock_plus: si se apagara, la app dejaría de verse y el video se detendría.
- El sonido va por el altavoz, salvo que haya audífonos.
- Para la foto que pide el operador, `lend()` cambia la cámara de la llamada por la trasera, o por la frontal para la cara, a 4K: la persona la apunta con el marco de la [verificación](#verificación), el operador ve lo mismo, y la foto es un cuadro de ese video. [Comprobado](../comprobaciones/flutter.md) `LentCameraService` la da como una `CameraService`, así que la pantalla es la misma de las demás fotos. Después, `reclaim()` abre de nuevo la de la llamada.
- Mientras piden una foto, su cámara va primero en la pantalla, y el video del operador debajo: así la cámara y su botón se ven sin deslizar.
- El botón de volver no deja la llamada: para salir, la persona cuelga.
- El manifiesto de Android lleva `INTERNET`, `CAMERA`, `RECORD_AUDIO` y `MODIFY_AUDIO_SETTINGS`, y el `Info.plist` de iOS, los dos textos de la [verificación](#verificación).

Plantilla: de [plantilla/call/flutter/](../plantilla/call/flutter/), se copian sin editar, en `lib/`, `data/repositories/call_repository.dart`, `data/services/room_service.dart`, `data/services/rtc_service.dart`, `domain/models/call_standing.dart`, `domain/models/room_signal.dart`, `ui/call/video_call_controller.dart` y los dos ViewModels de `ui/call/view_models/`, y si la app también verifica, `ui/call/lent_camera_service.dart`. Lo demás es punto de partida: las pantallas, sus rutas en `routing/call_routes.dart`, los textos, que se suman a `app_es.arb`, y las pruebas. Una app sin verificación quita `call_photo.dart` y su motivo, y toma de [plantilla/verification/flutter/](../plantilla/verification/flutter/) el `http.Client`, `ui/core/` y los errores. Una que verifica sin llamadas quita el enlace a la llamada de `verification_screen.dart`. `pubspec.yaml` agrega flutter_webrtc, path_provider y wakelock_plus.

## Web

Contrato: [despliegue.md](despliegue.md#caddy), [transversal.md](transversal.md#distribución), [transversal.md](transversal.md#recursos-de-terceros) y [sveltekit.md](sveltekit.md#push).

- La app que el repositorio publica en la web es una PWA en su propia ruta del dominio, `/<nombre>/`, que `release.yml` fija con `--base-href /<nombre>/` y que `id`, `start_url` y `scope` de `web/manifest.json` repiten.
- Se compila con `flutter build web --release --base-href /<nombre>/ --no-web-resources-cdn --csp`, con `--dart-define=API_BASE_URL=https://<dominio>` y `--dart-define=APP_VERSION=<versión del tag>`: `--no-web-resources-cdn` pone CanvasKit y Roboto en el build, y `--csp` quita el `eval` del JavaScript que genera. Sin la bandera, CanvasKit sale de `www.gstatic.com`. [Comprobado](../comprobaciones/flutter.md)
- `release.yml` copia `index.html` del build a `200.html`: el bloque `piece` de Caddy lo responde a una ruta que no es un archivo ([despliegue.md](despliegue.md#versiones)).
- El código propio de la web va detrás de imports condicionales, `export 'x_android.dart' if (dart.library.js_interop) 'x_web.dart'`, con una implementación por plataforma de cada servicio: las pruebas de la VM no cargan `package:web`. `kIsWeb` queda en `main.dart`.
- La URL es la ruta, como en la web: `main()` llama a `usePathUrlStrategy()`. Mientras carga la sesión, el router guarda la ruta con que abrió la app y la abre al entrar: una recarga o un aviso tocado abre la app en una ruta.
- La sesión es la cookie de la web, por `/api/auth/<método>/cookie` ([autenticacion.md](autenticacion.md#sesión)): el `http.Client` de la PWA no lleva `Authorization` ni refresca, y un 401 cierra la sesión. La sesión abierta se retoma con `GET /api/account`. `User-Agent` es el del navegador: un script no lo cambia.
- El campo del código por SMS es un `TextField` con `AutofillHints.oneTimeCode`, que el motor escribe como `autocomplete="one-time-code"`, más WebOTP, `navigator.credentials.get({otp})`, con un `AbortSignal` que se cancela al salir de la pantalla. sms_autofill no tiene implementación web. [Comprobado](../comprobaciones/flutter.md)
- Los avisos llegan por la Push API, sin el SDK de FCM, con lo que [sveltekit.md](sveltekit.md#push) pide a la web, y la suscripción lleva `app`, la carpeta de la pieza ([transversal.md](transversal.md#push)).
- `web/sw.js`, que se copia sin editar, es el service worker: la app lo registra como `sw.js?app=<pieza>&version=<versión>` con alcance `./`. Muestra cada push y avisa a una ventana abierta de su alcance por `postMessage`; al tocarlo, enfoca esa ventana y le pasa la ruta, o abre `new URL(navigate, registration.scope)`. Guarda una sola página, `offline.html`, en una caché con la versión en el nombre, y la responde a una navegación que la red pierde. Ninguna otra petición pasa por él.
- `web/flutter_bootstrap.js`, que se copia sin editar, arranca el motor con `fontFallbackBaseUrl: "fonts/"` y sin `serviceWorkerSettings`: sin el primero, las fuentes de respaldo salen de `fonts.gstatic.com`, y el de `flutter build web` registra `flutter_service_worker.js`, que se borra solo y reemplaza el de la app. [Comprobado](../comprobaciones/flutter.md)
- Después del build, `release.yml` corre `scripts/pwa.py`, que se copia sin editar. Copia a `fonts/` las fuentes de respaldo del emoji y de los símbolos, y con `--families` las de cada idioma de la app que Roboto no cubre, con las rutas que pide el motor del build; a `zxing-wasm/`, el lector de [Códigos de barras](#códigos-de-barras), y a `maplibre-gl/`, si la app usa maplibre_gl, `maplibre-gl.mjs`, `maplibre-gl-worker.mjs` y `maplibre-gl.css` de la versión que fija maplibre_gl_web, del paquete de npm revisado contra su integridad. `MapLibreMap.webLibrarySource` las nombra con `MapLibreJsSource.urls`: sin eso, el plugin la baja de unpkg.com. [Comprobado](../comprobaciones/flutter.md)
- Lo que la app dibuja con texto en una imagen, como un ícono del mapa, se dibuja otra vez cuando `PaintingBinding.instance.systemFonts` avisa: el motor baja la fuente de un emoji la primera vez que lo dibuja. [Comprobado](../comprobaciones/flutter.md)
- La CSP va en una etiqueta `meta` de `web/index.html`, con `default-src 'self'`, `script-src 'self' 'wasm-unsafe-eval'`, `worker-src 'self'`, `style-src 'self' 'unsafe-inline'`, e `img-src` y `connect-src` con `'self'` y los orígenes del estilo del mapa: CanvasKit es WebAssembly, el motor inserta estilos cuyo texto cambia con el navegador, y lo que la app carga de otro origen depende de ella. [Comprobado](../comprobaciones/flutter.md)
- Al abrir y cada vez que la pestaña vuelve a estar visible, la app pide `version.json` con `cache: 'no-store'` y lo compara con `APP_VERSION`. Si es otra y nadie ha tocado la página, `navigator.userActivation.hasBeenActive` en `false`, la recarga. Si ya la tocaron, no: puede tener algo escrito, y la recarga lo borraría. Muestra arriba de la app un aviso con el botón que la recarga, que se queda hasta que lo presionen y no tapa nada. El aviso va en el `builder` de `MaterialApp`, y la app debajo, dentro de un `Semantics` con `container: true`: sin él, la ruta abierta oculta el aviso a un lector de pantalla. [Comprobado](../comprobaciones/flutter.md) `package_info_plus` lee el mismo `version.json`, y no sirve para comparar.
- `web/manifest.json` lleva `id`, `start_url` y `scope` en la ruta, `display: standalone`, `lang`, el nombre de la app de Android y los colores de `brand/tokens/`, y `web/index.html`, `apple-touch-icon` y `apple-mobile-web-app-title`.
- En una pantalla ancha, la app ocupa una columna centrada, con el fondo del tema a los lados: el `builder` de `MaterialApp` la envuelve, y la columna le da su ancho a `MediaQuery`.

## WebSocket

Contrato: [transversal.md](transversal.md#websocket) y [autenticacion.md](autenticacion.md#websocket).

- El WebSocket va por `WebSocket.connect`, de `dart:io`, con el `User-Agent` y `Authorization` en `headers`.

## Pruebas

Estándares: las [recomendaciones de arquitectura](../fuentes/flutter/architecture-recommendations.yml) de Flutter y [*ProviderContainers/ProviderScopes*](../fuentes/riverpod/containers.mdx) de Riverpod.

- Una prueba reemplaza cada repositorio por su fake con `overrideWithValue`, en el `ProviderScope` de una prueba de widget o en el `ProviderContainer.test` de una sin widgets.
- Cada servicio, repositorio y ViewModel tiene pruebas unitarias de cada uno de sus métodos, y cada vista, pruebas de widget, que prueban también la navegación y la inyección de dependencias ([recomendaciones, *Test architectural components separately, and together.*](../fuentes/flutter/architecture-recommendations.yml)).
- Las pruebas usan fakes, y el código recibe sus dependencias para poder reemplazarlas por ellos ([recomendaciones, *Make fakes for testing (and write code that takes advantage of fakes.)*](../fuentes/flutter/architecture-recommendations.yml)).
- Una prueba sin widgets usa `ProviderContainer.test`, que se libera al terminar, y no `ProviderContainer` ([ProviderContainers/ProviderScopes, *Using a ProviderContainer for pure Dart applications*](../fuentes/riverpod/containers.mdx)).

## Entrega

Contrato: [transversal.md](transversal.md#distribución).

- CI construye la app de iOS en macOS con `flutter build ios --no-codesign`: sin una Mac, es la única revisión del proyecto de Xcode.
- El número de build es el que sigue al `+` en `version`, de `pubspec.yaml`.
- La versión de Android se compila con `flutter build appbundle`, con `--dart-define=API_BASE_URL=https://<dominio>`, como la de iOS ([transversal.md](transversal.md#distribución)), y se firma con la llave de subida que nombra `android/key.properties`, que git ignora. [Build and release an Android app](https://docs.flutter.dev/deployment/android)
- La versión de iOS es el `.ipa` de `flutter build ipa --export-options-plist=ios/ExportOptions.plist`, que CI sube a App Store Connect con `xcrun altool` y una llave de la API de App Store Connect. [Build and release an iOS app](https://docs.flutter.dev/deployment/ios)
- La PWA se compila y se publica como dice [Web](#web).
- El target `Runner` firma la configuración Release a mano, con el certificado Apple Distribution y el perfil de App Store de la app, y `ios/ExportOptions.plist` lleva `method` `app-store-connect`, `signingStyle` `manual` y ese perfil en `provisioningProfiles`. CI instala el certificado y el perfil desde sus secretos, con `scripts/apple.py`.

## Cumplimiento

| Sección | Cita | Convención | Herramienta |
| :--- | :--- | :--- | :--- |
| Videollamada | «La llamada es `VideoCallController`», «`RtcService` envuelve», «Para la foto que pide» | El controlador, los servicios, el repositorio, los modelos y los ViewModels, iguales a los de la plantilla | [scripts/verificar.py](../scripts/verificar.py) |
| Videollamada | «La llamada es `VideoCallController`», «La persona llama en», «`RtcService` envuelve», «La cámara se apaga», «Para la foto que pide», «El botón de volver» | Que la llamada vuelva de cada corte, que la cámara se apague fuera de la app, que la foto se tome sin salir de la llamada y devuelva la cámara, y que la persona llame solo si alguien atiende | La app de la plantilla con [scripts/infra/verification-app.sh](../scripts/infra/verification-app.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Verificación | «La cámara es `CameraService`», «`ViewfinderController` abre», «La foto es lo que muestra» | El servicio de la cámara, el recorte, el repositorio, el controlador y los ViewModels, iguales a los de la plantilla | [scripts/verificar.py](../scripts/verificar.py) |
| Verificación | «El repositorio completa» | Un `verified.dart` que no es el de la plantilla | [scripts/verificar.py](../scripts/verificar.py) |
| Verificación | «La cámara es `CameraService`», «`ViewfinderController` abre», «La foto es lo que muestra», «La persona ve la foto» | Que abra la cámara principal de cada lado, que la apague al salir de la app, que cada error diga qué hacer, que la foto salga recortada, derecha y sin metadatos y no quede en el dispositivo, y que la persona tome sus fotos, las mande y vea su resultado | La app de la plantilla con [scripts/infra/verification-app.sh](../scripts/infra/verification-app.sh), en [.github/workflows/infra.yml](../.github/workflows/infra.yml) de Canone |
| Tema | «Los widgets y el tema» | Material de material_ui | `deprecated_member_use` de `dart analyze --fatal-infos` en CI |
| Proyecto | «pubspec.lock» | `analysis_options.yaml` igual al de la plantilla | [scripts/verificar.py](../scripts/verificar.py) |
| OpenAPI y clientes | «La dirección» | `API_BASE_URL` es el origen del servidor, sin ruta | La comprobación de la app al arrancar, con su prueba |
| OpenAPI y clientes | «swagger_parser genera» | `swagger_parser.yaml` lleva en `generation` `serializer: freezed`, `http_client: http` y `response_mode: all_statuses` | [scripts/verificar.py](../scripts/verificar.py) |
| Estilo | «El analizador» | La lista de flutter_lints, riverpod_lint y los tipos estrictos | `dart analyze --fatal-infos` en CI |
| Proyecto | «`pubspec.yaml` declara» | Las versiones exactas de Riverpod | [scripts/verificar.py](../scripts/verificar.py) |
| Proyecto | «CI corre `dart run dependency_validator`» | Todo paquete que importa el código está declarado, y toda dependencia declarada se usa | `dart run dependency_validator` en CI |
| Estado | «La app arranca» | Un `ProviderScope` o un `UncontrolledProviderScope` en la raíz del `runApp` | `missing_provider_scope` de riverpod_lint |
| Web | «Se compila con», «`web/flutter_bootstrap.js`, que se copia», «Después del build» | La PWA sin recursos de otro origen: `--no-web-resources-cdn`, `web/flutter_bootstrap.js`, `scripts/pwa.py` y el lector de mobile_scanner en la PWA | La CSP de `web/index.html`, que bloquea lo que llegue de otro origen |
| Web | «`web/sw.js`, que se copia», «`web/flutter_bootstrap.js`, que se copia», «Después del build» | `web/sw.js` y `web/flutter_bootstrap.js` de cada PWA, y `scripts/pwa.py`, son los de la plantilla | [scripts/verificar.py](../scripts/verificar.py) y [scripts/copiar.py](../scripts/copiar.py) |
| Web | «La app que el repositorio», «La CSP va en una etiqueta», «`web/manifest.json` lleva `id`» | La ruta de `--base-href` en `release.yml` es `id`, `start_url` y `scope` del manifiesto, y `index.html` lleva la CSP con `default-src 'self'` y `style-src 'self' 'unsafe-inline'` | [scripts/verificar.py](../scripts/verificar.py) |
| Estilo | «El código cumple *DO format your code using `dart format`*» | *DO format your code using `dart format`* | `dart format --output=none --set-exit-if-changed` en CI |
| Estilo | «El código cumple *DO format your code using `dart format`*» | *DO use curly braces for all flow control statements* | `curly_braces_in_flow_control_structures` |
| Estilo | «El código cumple *PREFER using interpolation to compose strings and values*» | *PREFER using interpolation to compose strings and values*, *AVOID using curly braces in interpolation when not needed* y *AVOID using `Iterable.forEach()` with a function literal* | `prefer_interpolation_to_compose_strings`, `unnecessary_brace_in_string_interps` y `avoid_function_literals_in_foreach_calls` |
| Estilo | «*DO follow a consistent rule for `var` and `final` on local variables* con `final`» | *DO follow a consistent rule for `var` and `final` on local variables*, con `final` | `prefer_final_locals` y `prefer_final_in_for_each` |
| Estilo | «El código cumple *DON'T explicitly initialize variables to `null`*», «Una expresión», «Una lista, un mapa» | Las partes de *Usage* que nombra «Estilo» | `avoid_init_to_null`, `prefer_adjacent_string_concatenation`, `prefer_is_empty`, `prefer_is_not_empty`, `prefer_iterable_whereType`, `prefer_function_declarations_over_variables`, `unnecessary_lambdas`, `unnecessary_getters_setters`, `unnecessary_this`, `prefer_initializing_formals`, `empty_constructor_bodies`, `unnecessary_new` y `unnecessary_const` |
| Estilo | «El tipo de una colección» | Ni `Map()` ni `Set()` sin nombre | `prefer_collection_literals` |
| Tipos | «El código cumple *AVOID writing incomplete generic types*» | *AVOID writing incomplete generic types* | `strict-raw-types` |
| Tipos | «El código cumple *AVOID writing incomplete generic types*» | *PREFER using function type syntax for parameters* | `use_function_type_syntax_for_parameters` |
| Tipos | «El código cumple *DO type annotate variables without initializers*» | *DO type annotate variables without initializers* | `prefer_typing_uninitialized_variables` |
| Tipos | «El código cumple *DO type annotate variables without initializers*» | *DON'T type annotate initializing formals*, *DON'T specify a return type for a setter* y *DON'T use the legacy typedef syntax* | `type_init_formals`, `avoid_return_types_on_setters` y `prefer_generic_function_type_aliases` |
| Tipos | «El código cumple *DO type annotate variables without initializers*» | *DON'T redundantly type annotate initialized local variables* y *DON'T annotate inferred parameter types on function expressions* | `omit_local_variable_types` y `avoid_types_on_closure_parameters` |
| Tipos | «El código cumple *DO type annotate variables without initializers*» | *DO annotate with `dynamic` instead of letting inference fail* | `strict-inference` y `strict_top_level_inference` |
| Tipos | «Una función, un método» | Los tipos de retorno y de parámetro de una función que no es local y no sobrescribe a otra | `strict_top_level_inference` |
| Paquetes | «El código cumple *DO use strings in `part of` directives*» | *DO use strings in `part of` directives*, *DON'T import libraries that are inside the `src` directory of another package* y *DON'T allow an import path to reach into or out of `lib`* | `use_string_in_part_of_directives`, `implementation_imports`, `avoid_relative_lib_imports` y el analizador, que no resuelve un import relativo que sale de `lib` |
| Paquetes | «El código cumple *PREFER relative import paths*» | *PREFER relative import paths* | `prefer_relative_imports` |
| Paquetes | «El código cumple *DO place `dart:` imports before other imports*» | *DO place `dart:` imports before other imports*, *DO place `package:` imports before relative imports*, *DO specify exports in a separate section after all imports* y *DO sort sections alphabetically* | `directives_ordering` |
| Paquetes | «El código cumple *DON'T explicitly name libraries*» | *DON'T explicitly name libraries* | `unnecessary_library_name` |
| Nombres | «El código cumple *PREFER using `lowerCamelCase` for constant names*» | *PREFER using `lowerCamelCase` for constant names* | `constant_identifier_names` |
| Nombres | «El código cumple *DO name extensions using `UpperCamelCase`*» | *DO name extensions using `UpperCamelCase`*, *DO name import prefixes using `lowercase_with_underscores`*, *DO name other identifiers using `lowerCamelCase`* y *DON'T use a leading underscore for identifiers that aren't private* | `camel_case_extensions`, `library_prefixes`, `non_constant_identifier_names`, `no_leading_underscores_for_local_identifiers` y `no_leading_underscores_for_library_prefixes` |
| Nombres | «Las clases, los enums» | Las clases, los enums y los typedefs en `UpperCamelCase` | `camel_case_types` |
| Nombres | «Los paquetes» | Los archivos `.dart` y el paquete en `lowercase_with_underscores` | `file_names` y `package_names` |
| Clases y funciones | «El código cumple *AVOID returning `this` from methods just to enable a fluent interface*» | *AVOID returning `this` from methods just to enable a fluent interface* y *AVOID positional boolean parameters* | `avoid_returning_this` y `avoid_positional_boolean_parameters` |
| Clases y funciones | «El código cumple *DO override `hashCode` if you override `==`*» | *DO override `hashCode` if you override `==`*, *DON'T define a setter without a corresponding getter* y *DON'T make the parameter to `==` nullable* | `hash_and_equals`, `avoid_setters_without_getters` y el aviso `non_nullable_equals_parameter` del analizador |
| Excepciones | «Todo `catch`» | Un `catch` sin `on` que no pasa lo que atrapa con `rethrow`, `Completer.completeError`, `Future.error` o `FlutterError.reportError` | `avoid_catches_without_on_clauses` |
| Excepciones | «El código cumple» | *DO use `rethrow` to rethrow a caught exception* y *DON'T explicitly catch `Error` or types that implement it* | `use_rethrow_when_possible` y `avoid_catching_errors` |
