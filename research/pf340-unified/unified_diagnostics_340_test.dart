import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:playforge/features/runtime/presentation/unified_diagnostics_340.dart';

void main() {
  final spec = diagnosticCases340.first;
  final pass = <String, dynamic>{
    'status': spec.statuses.first, 'message': spec.markers.first,
  };
  test('positive result requires exact native evidence and status', () {
    expect(classifyDiagnostic340(spec, pass, 1).verdict, DiagnosticVerdict340.pass);
    expect(classifyDiagnostic340(spec, {...pass, 'status': 'failed'}, 1).verdict, DiagnosticVerdict340.fail);
    expect(classifyDiagnostic340(spec, {...pass, 'message': 'fake ${spec.markers.first}'}, 1).verdict, DiagnosticVerdict340.fail);
    expect(classifyDiagnostic340(spec, {'status': 'cancelled'}, 1).verdict, DiagnosticVerdict340.blocked);
    expect(classifyDiagnostic340(spec, {...pass, 'message': '${spec.markers.first}\n${spec.markers.first.replaceAll('_OK', '_FAILED')}'}, 1).verdict, DiagnosticVerdict340.fail);
  });
  test('serial batch does not hide failures; skips later cases when cancelled', () async {
    final seen = <String>[];
    final results = await runDiagnostics340(
      cases: diagnosticCases340.take(3),
      invoke: (op) async { seen.add(op); if (seen.length == 1) return pass; throw StateError('fixture fail'); },
      mayContinue: () => seen.length < 2,
      onStart: (_) {},
      onResult: (_) {},
    );
    expect(seen.length, 2);
    expect(results.map((r) => r.verdict), [
      DiagnosticVerdict340.pass, DiagnosticVerdict340.fail, DiagnosticVerdict340.blocked,
    ]);
    expect(diagnosticReport340(results), contains('pass=1 fail=1 blocked=1 manual_pending=9'));
    expect(diagnosticReport340(results), contains('operation=gtaV result=BLOCKED'));
  });
  test('native security review is blocked, not a graphics pass or failure', () async {
    final graphics = diagnosticCases340.firstWhere(
        (c) => c.operation == 'testAndroidGraphics');
    final results = await runDiagnostics340(
      cases: [graphics],
      invoke: (_) async => throw PlatformException(
          code: 'SECURITY_REVIEW', message: 'Execution suspended'),
      mayContinue: () => true,
      onStart: (_) {},
      onResult: (_) {},
    );
    expect(results.single.verdict, DiagnosticVerdict340.blocked);
    expect(results.single.report, contains('SECURITY_REVIEW'));
    expect(diagnosticReport340(results), contains('pass=0 fail=0 blocked=1'));
  });
  test('long boot logs retain late Wine evidence without relaxing verdicts', () {
    final graphics = diagnosticCases340.firstWhere(
        (c) => c.operation == 'testWineVirgl255');
    final boot = List.filled(1200, '[ 2.00] kernel boot message').join('\n');
    const failure = 'PF255_FEATURE_REQUEST=a100 HRESULT=0x80004005 RETURNED=0000';
    final result = classifyDiagnostic340(graphics, {
      'status': 'failed',
      'message': 'PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL_FAILED\n'
          'Missing markers: [PF255B_FEATURE_10_1_CONFIRMED]\n'
          '$boot\n$failure\nRGBA state: MISSING_BOUNDARY; bytes=0',
    }, 4);
    expect(result.verdict, DiagnosticVerdict340.fail);
    expect(result.report, contains('middle of native log omitted'));
    expect(result.report, contains(failure));
    expect(result.report.length, lessThanOrEqualTo(24000));
    final compact = diagnosticReport340([result], compact: true);
    expect(compact, contains('operation=testWineVirgl255 result=FAIL'));
    expect(compact, contains(failure));
    expect(compact, contains('RGBA state: MISSING_BOUNDARY; bytes=0'));
    expect(compact, isNot(contains('kernel boot message')));
  });
  test('all operation identifiers are unique and no imports or updates are invoked', () {
    final ops = diagnosticCases340.map((c) => c.operation).toList();
    expect(ops.toSet().length, ops.length);
    expect(ops.every((x) => x.startsWith('test') || x == 'auditLinuxGuestReadiness'), isTrue);
  });
}
