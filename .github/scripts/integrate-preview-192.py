from pathlib import Path
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:150],d.count(a))
    d=d.replace(a,b)
u("import '../../../core/runtime/runtime_bridge.dart';","import '../../../core/runtime/runtime_bridge.dart';\nimport 'forward_control_192_panel.dart';")
u('  bool _forward191Sent = false;','''  bool _forward191Sent = false;
  bool _forward192EverReady = false;
  int _forward192TapCount = 0;''')
u('      _forward191Sent = false;','''      _forward191Sent = false;
      _forward192EverReady = false;
      _forward192TapCount = 0;''')
u('                          _forward191Ready = ready191;','''                          _forward191Ready = ready191;
                          _forward192EverReady = _forward192EverReady || ready191;''')
u("if (operation == 'testWineGame191') {\n                          final movementOk", "if (operation == 'testWineGame191') {\n                          final movementOk")
# Add independent UI facts to the result, including unsuccessful runs.
anchor="        setState(() {"
# Find the result assignment in the generated app, not any unrelated setState.
idx=d.index("final gameMarker = gameOk")
end=d.index("_x11Result = result;",idx)
at=d.rfind("setState(() {",idx,end)
assert at>=idx
d=d[:at]+'''if (operation == 'testWineGame191') {
          final message192 = result['message']?.toString() ?? '';
          result['message'] = '$message192\\nForward image received: ${_controlBefore191 != null}\\nForward button became ready: $_forward192EverReady\\nForward button taps: $_forward192TapCount\\nForward request accepted: $_forward191Sent';
        }
        '''+d[at:]
u('    setState(() => _forward191Sending = true);','''    setState(() {
      _forward191Sending = true;
      _forward192TapCount++;
    });''')
# Put the controls outside the scroll view, visible even when the user starts
# the diagnostic from an item far below the top of the list.
u('Widget build(BuildContext context) => ListView(','''Widget build(BuildContext context) => Column(
      children: [
        if (_x11Operation == 'testWineGame191')
          ForwardControl192Panel(
            arabic: widget.locale.languageCode == 'ar',
            ready: _forward191Ready,
            sending: _forward191Sending,
            sent: _forward191Sent,
            onForward: _sendForward191,
          ),
        Expanded(child: ListView(''')
u('      );\n\n  Widget _diagnosticReport()', '      )),\n      ],\n    );\n\n  Widget _diagnosticReport()')
# Do not offer a second copy of the active button inside the scroll view.
u("""              FilledButton(onPressed: _busy && _forward191Ready && !_forward191Sending && !_forward191Sent ? _sendForward191 : null,
                child: Text(_forward191Sent ? t('تم إرسال الحركة', 'Forward sent') : t('تقدم ↑', 'Forward ↑'))),""","""              Text(t('زر الحركة مثبت أعلى الشاشة.', 'The forward button is fixed at the top.')),""")
u("if (_x11Operation == 'testWineGame191' && _x11Result?['controlFrames191'] is List &&","if (_x11Result?['controlFrames191'] is List &&")
ui.write_text(d)
panel=ui.parent/"forward_control_192_panel.dart"
panel.write_text('''import 'package:material_ui/material_ui.dart';

class ForwardControl192Panel extends StatelessWidget {
  const ForwardControl192Panel({super.key, required this.arabic,
    required this.ready, required this.sending, required this.sent,
    required this.onForward});
  final bool arabic;
  final bool ready;
  final bool sending;
  final bool sent;
  final VoidCallback onForward;
  @override
  Widget build(BuildContext context) {
    final enabled = ready && !sending && !sent;
    final status = sent
        ? (arabic ? 'تم قبول طلب الحركة' : 'Forward request accepted')
        : sending
            ? (arabic ? 'جار إرسال الطلب' : 'Sending forward request')
            : enabled
                ? (arabic ? 'اللعبة جاهزة — اضغط الآن' : 'Game ready — tap now')
                : (arabic ? 'بانتظار جاهزية اللعبة' : 'Waiting for game readiness');
    return Material(
      color: Theme.of(context).colorScheme.surface,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Text(status, textAlign: TextAlign.center),
          const SizedBox(height: 6),
          SizedBox(width: double.infinity, child: FilledButton(
            key: const ValueKey('forward192-pinned'),
            onPressed: enabled ? onForward : null,
            child: Text(arabic ? 'تقدم ↑' : 'Forward ↑'),
          )),
        ]),
      ),
    );
  }
}
''')
test=Path("test/forward_control_192_panel_test.dart")
test.write_text('''import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:playforge/features/runtime/presentation/forward_control_192_panel.dart';

void main() {
  testWidgets('pinned forward stays visible while list scrolls and is gated',
      (tester) async {
    var taps = 0;
    Future<void> show(bool ready, bool sending, bool sent) async {
      await tester.pumpWidget(MaterialApp(home: Scaffold(body: Column(children: [
        ForwardControl192Panel(arabic: false, ready: ready, sending: sending,
          sent: sent, onForward: () { taps++; }),
        Expanded(child: ListView.builder(itemCount: 100,
          itemBuilder: (context, index) => ListTile(title: Text('Item $index')))),
      ]))));
    }
    final key = find.byKey(const ValueKey('forward192-pinned'));
    await show(false, false, false);
    expect(tester.widget<FilledButton>(key).onPressed, isNull);
    await tester.drag(find.byType(ListView), const Offset(0,-2000));
    await tester.pumpAndSettle();
    expect(key.hitTestable(), findsOneWidget);
    await show(true, false, false);
    expect(key.hitTestable(), findsOneWidget);
    await tester.tap(key);
    expect(taps, 1);
    await show(true, true, false);
    expect(tester.widget<FilledButton>(key).onPressed, isNull);
    await show(true, false, true);
    expect(tester.widget<FilledButton>(key).onPressed, isNull);
    expect(taps, 1);
  });
}
''')
# Keep the previously reviewed bootstrap and native deadlines intact.
native=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=native.read_text()
old=' { "Forward not requested in time" }'
assert s.count(old)==1
s=s.replace(old,' { "Forward not requested in time; beforeHanded=" + synchronized(this) { controlBeforeHanded191 } + "; requestReady=" + forwardGate191.canRequest(child.isAlive, controlForeground191()) }')
native.write_text(s)
print("PLAYFORGE_192_PINNED_CONTROL_SCOPE_OK")
