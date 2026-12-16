package com.playforge.playforge

import android.content.Context
import android.os.Build
import android.view.InputDevice
import io.flutter.plugin.common.BinaryMessenger
import io.flutter.plugin.common.MethodChannel

/** Local controller preview preferences, isolated from game and runtime data. */
object EngineOptions {
    fun register(context: Context, messenger: BinaryMessenger) {
        val prefs = context.getSharedPreferences("playforge_input_preview", Context.MODE_PRIVATE)
        MethodChannel(messenger, "com.playforge/engine-options").setMethodCallHandler { call, result ->
            try {
                when (call.method) {
                    "load", "save" -> {
                        val current = prefs.getInt("layout", 0)
                        val next = if (call.method == "save") call.arguments as? Int else current
                        if (next == null || next !in 0..15) {
                            result.error("INVALID_LAYOUT", "Unknown layout", null)
                            return@setMethodCallHandler
                        }
                        val history = prefs.getString("history", "").orEmpty().split(',')
                            .mapNotNull { it.toIntOrNull() }.filter { it in 0..15 }
                        val previous = if (current == next) history else (listOf(current) + history).take(8)
                        if (current != next) {
                            prefs.edit().putInt("layout", next)
                                .putString("history", previous.joinToString(",")).apply()
                        }
                        result.success(mapOf("layout" to next, "history" to previous))
                    }
                    "device" -> {
                        val pads = InputDevice.getDeviceIds().map { InputDevice.getDevice(it) }
                            .filterNotNull()
                            .filter { !it.isVirtual && (it.supportsSource(InputDevice.SOURCE_GAMEPAD) ||
                                it.supportsSource(InputDevice.SOURCE_JOYSTICK)) }.map { it.name }
                        val features = listOf("android.hardware.usb.host", "android.hardware.bluetooth",
                            "android.hardware.touchscreen.multitouch", "android.hardware.vulkan.level")
                        result.success(mapOf("pads" to pads, "model" to Build.MODEL,
                            "api" to Build.VERSION.SDK_INT, "abi" to Build.SUPPORTED_ABIS.joinToString(", "),
                            "free" to context.filesDir.usableSpace,
                            "features" to features.map { context.packageManager.hasSystemFeature(it) }))
                    }
                    else -> result.notImplemented()
                }
            } catch (_: Exception) {
                result.error("OPTIONS_ERROR", "Cannot read device or preferences", null)
            }
        }
    }
}
