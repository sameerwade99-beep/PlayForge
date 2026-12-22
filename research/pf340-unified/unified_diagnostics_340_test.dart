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
  test('all operation identifiers are unique and no imports or updates are invoked', () {
    final ops = diagnosticCases340.map((c) => c.operation).toList();
    expect(ops.toSet().length, ops.length);
    expect(ops.every((x) => x.startsWith('test') || x == 'auditLinuxGuestReadiness'), isTrue);
  });
}
