package com.playforge.playforge

import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val channelName = "com.playforge/runtime"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getDeviceInfo" -> {
                        result.success(
                            mapOf(
                                "manufacturer" to Build.MANUFACTURER,
                                "model" to Build.MODEL,
                                "device" to Build.DEVICE,
                                "androidVersion" to Build.VERSION.RELEASE,
                                "sdkInt" to Build.VERSION.SDK_INT,
                                "supportedAbis" to Build.SUPPORTED_ABIS.toList(),
                                "primaryAbi" to Build.SUPPORTED_ABIS.firstOrNull().orEmpty(),
                                "nativeLibraryDir" to applicationInfo.nativeLibraryDir,
                                "filesDir" to filesDir.absolutePath,
                                "packageName" to packageName
                            )
                        )
                    }
                    else -> result.notImplemented()
                }
            }
    }
}
