import 'package:flutter_test/flutter_test.dart';
import 'package:PIEZA/config/api_base_url.dart';

void main() {
  test('the origin of the server is read as it is', () {
    expect(readApiBaseUrl('https://example.com'), Uri.parse('https://example.com'));
    expect(readApiBaseUrl('http://10.0.2.2:8000/'), Uri.parse('http://10.0.2.2:8000'));
  });

  test('the app does not start without an origin', () {
    for (final value in [
      '',
      'example.com',
      'ftp://example.com',
      'https://example.com/api',
      'https://example.com?x=1',
      'https://example.com#top',
    ]) {
      expect(() => readApiBaseUrl(value), throwsArgumentError, reason: value);
    }
  });
}
