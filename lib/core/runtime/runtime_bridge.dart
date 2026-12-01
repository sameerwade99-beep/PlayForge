import 'package:flutter/services.dart';

class RuntimeBridge {
  static const MethodChannel _channel =
      MethodChannel('com.playforge/runtime');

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
}
