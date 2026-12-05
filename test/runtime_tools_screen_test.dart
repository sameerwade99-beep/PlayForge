import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:playforge/features/runtime/presentation/runtime_tools_screen.dart';

void main() {
  testWidgets('runtime center prioritizes the active workflow and hides advanced tools',
      (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: Scaffold(body: RuntimeToolsScreen(locale: Locale('en'))),
    ));
    expect(find.text('Runtime center'), findsOneWidget);
    expect(find.text('Linux and Wine experimental path'), findsOneWidget);
    expect(find.text('Import Linux guest review archive'), findsOneWidget);
    expect(find.text('Test pinned Box64 version'), findsNothing);
    final advanced = find.text('Advanced diagnostics');
    final mainScroll = find.descendant(of: find.byType(ListView).first, matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(advanced, 250, scrollable: mainScroll);
    await tester.tap(advanced);
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('Test pinned Box64 version'), 200, scrollable: mainScroll);
    expect(find.text('Test pinned Box64 version'), findsOneWidget);
  });

  testWidgets('runtime center supports Arabic labels', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: Scaffold(body: RuntimeToolsScreen(locale: Locale('ar'))),
    ));
    expect(find.text('مركز المحركات'), findsOneWidget);
    expect(find.text('مسار Linux وWine التجريبي'), findsOneWidget);
  });
}
