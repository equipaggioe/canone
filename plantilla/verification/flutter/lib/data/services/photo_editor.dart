import 'dart:isolate';
import 'dart:math';
import 'dart:typed_data';
import 'dart:ui';

import 'package:flutter/painting.dart' show Alignment, BoxFit;

import 'package:image/image.dart' as image;

// The longer side of a photo, in pixels: a document is read, and a photo weighs less than 1 MB.
const _longest = 2000;
const _quality = 90;

/// The centered part of a picture of [size] with [ratio]: what [BoxFit.cover] shows of it.
Rect cropArea(Size size, double ratio) {
  final kept = size.aspectRatio > ratio
      ? Size(size.height * ratio, size.height)
      : Size(size.width, size.width / ratio);
  return Alignment.center.inscribe(kept, Offset.zero & size);
}

/// The size [area] is kept at: its own, or a smaller one with the same ratio.
(int, int) keptSize(Rect area) {
  final scale = min(1, _longest / area.longestSide);
  return ((area.width * scale).round(), (area.height * scale).round());
}

/// The part of the photo in [bytes] with [ratio], upright, without its metadata, as a JPEG.
Future<Uint8List> croppedPhoto(Uint8List bytes, double ratio) async {
  // The codec of the engine turns the picture as its EXIF says.
  final codec = await instantiateImageCodec(bytes);
  final picture = (await codec.getNextFrame()).image;
  codec.dispose();
  final area = cropArea(Size(picture.width.toDouble(), picture.height.toDouble()), ratio);
  final (width, height) = keptSize(area);
  final recorder = PictureRecorder();
  Canvas(recorder).drawImageRect(
    picture,
    area,
    Rect.fromLTWH(0, 0, width.toDouble(), height.toDouble()),
    Paint()..filterQuality = FilterQuality.medium,
  );
  final drawing = recorder.endRecording();
  final kept = await drawing.toImage(width, height);
  final pixels = await kept.toByteData();
  picture.dispose();
  drawing.dispose();
  kept.dispose();
  final data = pixels!.buffer;
  // The engine writes no JPEG, and doing it takes longer than a frame.
  return Isolate.run(
    () => image.encodeJpg(
      image.Image.fromBytes(width: width, height: height, bytes: data, numChannels: 4),
      quality: _quality,
    ),
  );
}
