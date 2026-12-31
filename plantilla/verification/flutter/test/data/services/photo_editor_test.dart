import 'dart:typed_data';
import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as image;
import 'package:PIEZA/data/services/photo_editor.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('the area is the centered part with the ratio', () {
    expect(cropArea(const Size(1920, 1080), 1), const Rect.fromLTWH(420, 0, 1080, 1080));
    expect(cropArea(const Size(1080, 1920), 3 / 2), const Rect.fromLTWH(0, 600, 1080, 720));
    expect(cropArea(const Size(1500, 1000), 3 / 2), const Rect.fromLTWH(0, 0, 1500, 1000));
  });

  test('a large area shrinks, and a small one stays', () {
    expect(keptSize(const Rect.fromLTWH(0, 0, 3240, 2160)), (2000, 1333));
    expect(keptSize(const Rect.fromLTWH(0, 0, 640, 480)), (640, 480));
  });

  test('a photo comes out upright, cropped and without its metadata', () async {
    // The sensor lies on its side: red is on the left once the picture is turned.
    final sensor = image.Image(width: 160, height: 90);
    for (final pixel in sensor) {
      pixel.setRgb(pixel.y >= 45 ? 255 : 0, 0, pixel.y >= 45 ? 0 : 255);
    }
    sensor.exif.imageIfd.orientation = 6;
    sensor.exif.imageIfd.make = 'phone';

    final photo = image.decodeJpg(await croppedPhoto(image.encodeJpg(sensor), 3 / 2))!;

    expect((photo.width, photo.height), (90, 60));
    expect(photo.exif.imageIfd.make, isNull);
    expect(photo.getPixel(10, 30).r, greaterThan(200));
    expect(photo.getPixel(80, 30).b, greaterThan(200));
  });

  test('what is not a picture throws', () {
    expect(croppedPhoto(Uint8List(8), 1), throwsException);
  });
}
