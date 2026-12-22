import 'package:flutter/services.dart';

/// Native method results only. Never interpret a game log, screenshot, or host
/// CI success as a device regression result.
enum DiagnosticVerdict340 { pass, fail, blocked }

class DiagnosticCase340 {
  const DiagnosticCase340(this.operation, this.labelAr, this.labelEn,
      this.statuses, this.markers, {this.deep = false});
  final String operation, labelAr, labelEn;
  final List<String> statuses, markers;
  final bool deep;
}

const diagnosticCases340 = <DiagnosticCase340>[
  DiagnosticCase340('testPinnedBox64Version', 'إصدار Box64', 'Box64 version',
      ['version_verified'], ['PLAYFORGE_BOX64_VERSION_OK']),
  DiagnosticCase340('testPinnedPRootVersion', 'إصدار PRoot', 'PRoot version',
      ['version_verified'], ['PLAYFORGE_PROOT_VERSION_OK']),
  DiagnosticCase340('testPinnedDebianProbe', 'Debian 12 المصغر', 'Minimal Debian 12',
      ['guest_verified'], ['PLAYFORGE_DEBIAN_MINIMAL_OK']),
  DiagnosticCase340('testPinnedX86Guest', 'تنفيذ x86_64', 'x86_64 arithmetic',
      ['guest_verified'], ['PLAYFORGE_X86_64_EXEC_OK']),
  DiagnosticCase340('testQemuTciVersion', 'إصدار QEMU', 'QEMU TCI version',
      ['qemu_tci_version'], ['PLAYFORGE_ANDROID_QEMU_TCI_VERSION_OK']),
  DiagnosticCase340('testQemuTciArithmetic', 'حساب QEMU', 'QEMU TCI arithmetic',
      ['qemu_tci_arithmetic'], ['PLAYFORGE_ANDROID_QEMU_TCI_ARITHMETIC_OK']),
  DiagnosticCase340('testQemuTciModes', 'أوضاع المعالج والذاكرة', 'CPU modes and memory',
      ['qemu_tci_modes'], ['PLAYFORGE_ANDROID_QEMU_TCI_MODES_OK']),
  DiagnosticCase340('auditLinuxGuestReadiness', 'جاهزية Linux والموارد', 'Linux and resource readiness',
      ['linux_guest_readiness'], ['PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK', 'PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK']),
  DiagnosticCase340('testNativeWineLoaderVersion', 'محمل Wine الأصلي', 'Native Wine loader version',
      ['version_verified'], ['PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_OK']),
  DiagnosticCase340('testNativeWineServerVersion', 'WineServer الأصلي', 'Native WineServer version',
      ['version_verified'], ['PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_OK']),
  DiagnosticCase340('testWine11VersionBridge', 'جسر Wine 11', 'Wine 11 bridge',
      ['version_verified'], ['PLAYFORGE_WINE11_BRIDGE_OK']),
  DiagnosticCase340('testAndroidGraphics', 'OpenGL ES على Android', 'Android OpenGL ES',
      ['success'], ['PLAYFORGE_ANDROID_GLES_OK']),
  DiagnosticCase340('testAndroidVulkan', 'Vulkan على Android', 'Android Vulkan',
      ['success'], ['PLAYFORGE_ANDROID_VULKAN_OK', 'PLAYFORGE_VULKAN_TRIANGLE_OK']),
  DiagnosticCase340('testNativeVirgl250', 'VirGL الأصلي 250', 'Native VirGL 250',
      ['ok'], ['PLAYFORGE_ANDROID_250_NATIVE_VIRGL_OK']),
  DiagnosticCase340('testQemuVirgl253', 'رسم VirGL داخل الضيف 253', 'Guest VirGL drawing 253',
      ['ok'], ['PLAYFORGE_ANDROID_253_QEMU_VIRGL_GUEST_DRAW_OK'], deep: true),
  DiagnosticCase340('testWineVirgl254', 'Direct3D 11 عبر VirGL 254', 'Wine D3D11 VirGL 254',
      ['ok'], ['PLAYFORGE_ANDROID_254_WINE_D3D11_VIRGL_OK'], deep: true),
  DiagnosticCase340('testWineVirgl255', 'Direct3D FL10.1 عبر VirGL 255', 'Wine D3D FL10.1 VirGL 255',
      ['ok'], ['PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL_OK'], deep: true),
  DiagnosticCase340('testWineVirgl256', 'Direct3D مع محرك VirGL 256', 'Wine D3D VirGL 256',
      ['ok'], ['PLAYFORGE_ANDROID_256_WINE_D3D11_VIRGL_OK'], deep: true),
];

// These require different imports, interactive confirmation, a known fixture,
// a live Flutter frame consumer, or a user observation. Do not fake results.
const manualCases340 = <String, String>{
  'wineRawAndGui': 'Import the matching reviewed root/bootstrap and run the existing raw/GUI diagnostics.',
  'winePrefix': 'Use the existing prefix diagnostic and its memory gate.',
  'wineD3dResearch': 'Run later isolated D3D/native mapping research fixtures using their own reviewed inputs.',
  'frame64AndControls': 'Run the existing live frame/control fixture with its UI and verify 64/64.',
  'libraryExe': 'Select and launch a legally owned game through the existing library and explicit confirmation.',
  'audio': 'Confirm actual audio output; the PF339 library profile used Dummy audio.',
  'savePersistence': 'Confirm saves persist with a dedicated fixture; disposable sessions are not proof.',
  'gameFps': 'Measure actual game/display frame rate; root captures are not FPS.',
  'gtaV': 'Select and test the actual owned GTA V installation; no result inferred from Godot.',
};

class DiagnosticResult340 {
  const DiagnosticResult340(this.operation, this.verdict, this.reason, this.report,
      this.elapsedMs);
  final String operation, reason, report;
  final DiagnosticVerdict340 verdict;
  final int elapsedMs;
  String get status => verdict.name.toUpperCase();
  String format() => 'PF340_CASE operation=$operation result=$status elapsed_ms=$elapsedMs\n'
      'reason=$reason\n$report';
}

// Keep both the native summary and the final guest errors. A long Linux boot
// log must not hide the actual reason a Wine graphics probe failed.
String boundedDiagnosticLog340(String message) {
  const limit = 24000;
  if (message.length <= limit) {
    return message;
  }
  return '${message.substring(0, 8000)}\n'
      '[middle of native log omitted]\n'
      '${message.substring(message.length - 15960)}';
}

// Compact reports retain only the original native evidence. They do not
// synthesize markers or change any verdict.
String compactDiagnosticLog340(String report) {
  final selected = <String>{};
  const prefixes = <String>[
    'PLAYFORGE_', 'PlatformException(', 'MissingPluginException',
    'Process exit:', 'Output complete:', 'Stop reason:',
    'Verified engine', 'Original disk unchanged:', 'Ordered proof:',
    'RGBA state:', 'Missing markers:', 'Diagnostic | ', 'Wine renderer:',
    'Independent pixels OK:', 'RGBA SHA256:', 'PF249_', 'PF250C_',
    'PF255_FEATURE_REQUEST=', 'PF255B_', 'PF256B_', 'PF251_ANDROID_QEMU_RENDERER=',
    'PF250_GUEST_RENDERER=', 'PF250_VIRGL_GUEST_DRAW_OK',
    'PF257_ANDROID_VENUS_ADVERTISED_REQUIREMENTS=',
    'GPU buffer readback:', 'Host available RAM MiB:', 'Cache free MiB:',
  ];
  for (final raw in report.split('\n')) {
    final line = raw.trim();
    if (prefixes.any((prefix) => line.startsWith(prefix)) ||
        line.contains(':err:d3d:') ||
        line.contains('Failed to create command stream')) {
      selected.add(line.length > 300 ? '${line.substring(0, 300)}…' : line);
    }
  }
  if (selected.isEmpty && report.isNotEmpty) {
    return report.length > 600 ? '${report.substring(0, 600)}…' : report;
  }
  return selected.take(80).join('\n');
}

DiagnosticResult340 classifyDiagnostic340(DiagnosticCase340 spec,
    Map<String, dynamic> response, int elapsedMs) {
  final status = response['status']?.toString() ?? '';
  final message = response['message']?.toString() ?? '';
  final report = boundedDiagnosticLog340(message);
  final lines = message.split(RegExp(r'\r?\n')).map((x) => x.trim()).toList();
  final confirmed = spec.markers.every((marker) =>
      lines.any((line) => line == marker || line.startsWith('$marker: ')));
  final negative = lines.any((line) =>
      spec.markers.any((marker) => line.startsWith(marker.replaceFirst(RegExp(r'_OK$'), '_FAILED'))));
  if (spec.statuses.contains(status) && confirmed && !negative) {
    return DiagnosticResult340(spec.operation, DiagnosticVerdict340.pass,
        'Native status and required evidence matched.', report, elapsedMs);
  }
  if (status == 'cancelled' || status == 'blocked' ||
      lines.contains('PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_INSUFFICIENT')) {
    return DiagnosticResult340(spec.operation, DiagnosticVerdict340.blocked,
        'Cancelled or native resource/preflight gate not met.', report, elapsedMs);
  }
  return DiagnosticResult340(spec.operation, DiagnosticVerdict340.fail,
      'Expected native status and evidence not established (status=$status).',
      report, elapsedMs);
}

Future<List<DiagnosticResult340>> runDiagnostics340({
  required Iterable<DiagnosticCase340> cases,
  required Future<Map<String, dynamic>> Function(String) invoke,
  required bool Function() mayContinue,
  required void Function(DiagnosticCase340) onStart,
  required void Function(DiagnosticResult340) onResult,
}) async {
  final results = <DiagnosticResult340>[];
  for (final spec in cases) {
    DiagnosticResult340 value;
    if (!mayContinue()) {
      value = DiagnosticResult340(spec.operation, DiagnosticVerdict340.blocked,
          'Not started: cancelled or app not foreground.', '', 0);
    } else {
      onStart(spec);
      final timer = Stopwatch()..start();
      try {
        // No competing child process or artificial timeout: each native method
        // owns its original deadline, memory, storage and lifecycle checks.
        final response = await invoke(spec.operation);
        value = classifyDiagnostic340(spec, response, timer.elapsedMilliseconds);
      } catch (error) {
        final detail = error.toString();
        final securityReview = error is PlatformException &&
            error.code == 'SECURITY_REVIEW';
        final blocked = securityReview || detail.contains('CANDIDATE_BUSY') ||
            detail.contains('LINUX_GUEST_READINESS_FAILED') ||
            detail.contains('MissingPluginException');
        value = DiagnosticResult340(spec.operation,
            blocked ? DiagnosticVerdict340.blocked : DiagnosticVerdict340.fail,
            securityReview
                ? 'Stopped by native security review; no graphics result.'
                : blocked
                    ? 'Native method or prerequisite unavailable.'
                    : 'Native invocation failed.',
            boundedDiagnosticLog340(detail),
            timer.elapsedMilliseconds);
      } finally {
        timer.stop();
      }
    }
    results.add(value);
    onResult(value);
  }
  return results;
}

String diagnosticReport340(Iterable<DiagnosticResult340> results,
    {bool compact = false}) {
  final items = results.toList();
  int count(DiagnosticVerdict340 v) => items.where((r) => r.verdict == v).length;
  final manual = manualCases340.entries.map((e) =>
      'PF340_CASE operation=${e.key} result=BLOCKED reason=${e.value}');
  return [
    'PlayForge PF340 — device regression report, not game certification',
    'PF340_BATCH pass=${count(DiagnosticVerdict340.pass)} fail=${count(DiagnosticVerdict340.fail)} blocked=${count(DiagnosticVerdict340.blocked)} manual_pending=${manualCases340.length}',
    ...items.map((e) => compact
        ? DiagnosticResult340(e.operation, e.verdict, e.reason,
                compactDiagnosticLog340(e.report), e.elapsedMs)
            .format()
        : e.format()),
    ...manual,
  ].join('\n\n');
}
