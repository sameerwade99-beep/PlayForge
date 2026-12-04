import 'package:flutter/services.dart';

class RuntimeBridge {
  static const MethodChannel _channel =
      MethodChannel('com.playforge/runtime');

  static Future<Map<String, dynamic>> testX86Probe() async {
    final result = await _channel.invokeMapMethod<String, dynamic>('testX86Probe');
    if (result == null) {
      throw PlatformException(code: 'EMPTY_RESULT', message: 'No x86 probe result.');
    }
    return result;
  }

  static Future<String> testWineVersionProbe() async {
    return await _channel.invokeMethod<String>('testWineVersionProbe') ?? 'EMPTY_RESULT';
  }

  static Future<String> testDebianProbe() async {
    return await _channel.invokeMethod<String>('testDebianProbe') ?? 'EMPTY_RESULT';
  }

  static Future<Map<String, dynamic>> x11(String operation) async {
    final result = await _channel.invokeMapMethod<String, dynamic>(operation);
    if (result == null) {
      throw PlatformException(code: 'EMPTY_RESULT', message: 'No X11 result.');
    }
    return result;
  }

  static Future<Map<String, dynamic>> testWine() async {
    final result = await _channel.invokeMapMethod<String, dynamic>('testWine');
    if (result == null) {
      throw PlatformException(code: 'EMPTY_RESULT', message: 'No Wine test result.');
    }
    return result;
  }

  static Future<Map<String, dynamic>> extractWine() async {
    final result = await _channel.invokeMapMethod<String, dynamic>('extractWine');
    if (result == null) {
      throw PlatformException(code: 'EMPTY_RESULT', message: 'No extraction result.');
    }
    return result;
  }

  static Future<Map<String, dynamic>> downloadWine() async {
    final result = await _channel.invokeMapMethod<String, dynamic>('downloadWine');
    if (result == null) {
      throw PlatformException(code: 'EMPTY_RESULT', message: 'No Wine download result.');
    }
    return result;
  }

  static Future<List<Map<String, dynamic>>> testRuntimeTools() async {
    final result = await _channel.invokeListMethod<dynamic>('testRuntimeTools');
    if (result == null) {
      throw PlatformException(code: 'EMPTY_RESULT', message: 'No runtime test results.');
    }
    return result.map((item) => Map<String, dynamic>.from(item as Map)).toList();
  }

  static Future<Map<String, dynamic>> getDeviceInfo() async {
    final result =
        await _channel.invokeMapMethod<String, dynamic>('getDeviceInfo');
    if (result == null) {
      throw PlatformException(
        code: 'EMPTY_RESULT',
        message: 'Android runtime bridge returned no device information.',
      );
    }
    return result;
  }

  static Future<Map<String, dynamic>> testBox64() async {
    final result = await _channel.invokeMapMethod<String, dynamic>('testBox64');
    if (result == null) {
      throw PlatformException(
        code: 'EMPTY_RESULT',
        message: 'Box64 execution test returned no result.',
      );
    }
    return result;
  }

  static Future<Map<String, dynamic>> installBox64() async {
    final result =
        await _channel.invokeMapMethod<String, dynamic>('installBox64');
    if (result == null) {
      throw PlatformException(
        code: 'EMPTY_RESULT',
        message: 'Box64 installer returned no result.',
      );
    }
    return result;
  }
}
