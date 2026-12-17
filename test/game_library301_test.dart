import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:playforge/features/library/presentation/game_library_screen.dart';

void main() {
  const channel = MethodChannel('com.playforge/library301');
  final calls = <String>[];
  final records = <Map<String, dynamic>>[];
  setUp(() {
    calls.clear();
    records.clear();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      calls.add(call.method);
      switch (call.method) {
        case 'list':
          return records;
        case 'pickFolder':
          return ['bin/game.exe'];
        case 'pickExe':
          return null;
        case 'add':
          expect(call.arguments, {'index': 0});
          records.add({
            'id': '1', 'name': 'game', 'path': 'bin/game.exe',
            'architecture': 'x86_64', 'folder': true, 'cpu': 8,
            'ram': 3072, 'resolution': '1280x720',
          });
          return records.last;
        case 'cancelSelection':
          return null;
        case 'verify':
          return {'status': 'verified_header', 'architecture': 'x86_64'};
        default:
          throw PlatformException(code: 'UNEXPECTED', message: call.method);
      }
    });
  });
  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });

  Widget app(Locale locale) => MaterialApp(
    home: Scaffold(body: Directionality(
      textDirection: locale.languageCode == 'ar' ? TextDirection.rtl : TextDirection.ltr,
      child: GameLibraryScreen(locale: locale),
    )),
  );

  testWidgets('folder picker adds an actual library record; verify calls native', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Choose game folder'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('bin/game.exe'));
    await tester.pumpAndSettle();
    expect(calls, containsAllInOrder(['list', 'pickFolder', 'add', 'list', 'cancelSelection']));
    expect(find.text('game'), findsOneWidget);
    await tester.ensureVisible(find.text('Verify file'));
    await tester.tap(find.text('Verify file'));
    await tester.pumpAndSettle();
    expect(calls, contains('verify'));
    expect(find.text('External game launch and controls are not validated yet.'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    expect(find.text('game'), findsOneWidget);
  });

  testWidgets('Arabic file picker cancellation leaves library unchanged', (tester) async {
    await tester.pumpWidget(app(const Locale('ar')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('اختيار EXE'));
    await tester.pumpAndSettle();
    expect(calls, contains('pickExe'));
    expect(calls, isNot(contains('add')));
    expect(find.text('مكتبتك فارغة حاليا'), findsOneWidget);
    expect(Directionality.of(tester.element(find.text('مكتبة الألعاب'))), TextDirection.rtl);
  });
}
