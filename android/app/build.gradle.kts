plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

android {
    namespace = "com.playforge.playforge"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "com.playforge.playforge"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    packaging {
        jniLibs {
            // Extract bundled Box64 into nativeLibraryDir, Android's packaged-code location.
            useLegacyPackaging = true
            // Preserve the exact reviewed Box64 ELF bytes; do not strip or rewrite this binary.
            keepDebugSymbols.add("**/libbox64.so")
            keepDebugSymbols.add("**/libproot.so")
            keepDebugSymbols.add("**/libproot-loader.so")
            keepDebugSymbols.add("**/libplayforge_native_wineserver.so")
            keepDebugSymbols.add("**/libplayforge_native_wine.so")
            keepDebugSymbols.add("**/libplayforge_native_ntdll.so")
            keepDebugSymbols.add("**/libplayforge_native_memory_probe.so")
            keepDebugSymbols.add("**/libplayforge_qemu_tci.so")
        }
    }

    val previewPassword = System.getenv("PLAYFORGE_KEYSTORE_PASSWORD")
    if (!previewPassword.isNullOrEmpty()) {
        signingConfigs.getByName("debug").apply {
            storeFile = file("${System.getProperty("user.home")}/.android/playforge-preview.p12")
            storeType = "PKCS12"
            storePassword = previewPassword
            keyAlias = "playforge"
            keyPassword = previewPassword
        }
    }

    buildTypes {
        release {
            // TODO: Add your own signing config for the release build.
            // Signing with the debug keys for now, so `flutter run --release` works.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}

dependencies {
    implementation("org.apache.commons:commons-compress:1.28.0")
    implementation("org.tukaani:xz:1.10")
    testImplementation("junit:junit:4.13.2")
}
