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
            'id': '1',
            'name': 'game',
            'path': 'bin/game.exe',
            'architecture': 'x86_64',
            'folder': true,
            'cpu': 8,
            'ram': 3072,
            'resolution': '1280x720',
          });
          return records.last;
        case 'cancelSelection':
          return null;
        case 'prepare':
          expect(call.arguments, {'id': '1'});
          return {
            'status': 'staged_not_executed',
            'files': 2,
            'bytes': 1048576,
            'cpu': 8,
            'ram': 3072,
            'resolution': '1280x720',
            'architecture': 'x86_64'
          };
        case 'buildGuestDisk':
          expect(call.arguments, {'id': '1'});
          return {
            'status': 'disk_not_executed',
            'files': 2,
            'bytes': 1048576,
            'cpu': 8,
            'ram': 3072,
            'resolution': '1280x720',
            'sha256': 'test-digest',
            'sessionStatus': 'config_ready_not_executed',
            'sessionConfigSha256': 'test-config'
          };
        case 'validatePreparedSession':
          expect(call.arguments, {'id': '1'});
          return {
            'status': 'prepared_session_verified_not_executed',
            'bytes': 1048576,
            'userGameExecuted': false
          };
        case 'launchPreparedGame317':
          expect(call.arguments, {'id': '1'});
          return {
            'status': 'library_session_complete',
            'exitCode': 23,
            'phases': 'PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit=23',
            'reason': '',
            'log': ''
          };
        case 'discardPrepared':
          expect(call.arguments, {'id': '1'});
          return null;
        case 'testFixedProfile309':
          expect(call.arguments, anyOf(4, 8, 312, 313, 314, 315, 316));
          return {
            'status': 'fixed_profile_ok',
            'cpu': [312, 313, 314, 315, 316].contains(call.arguments)
                ? 8
                : call.arguments,
            'userGameExecuted': false,
            'controlsVerified': false,
            'phases': 'PF311_ANDROID_FIXED_PROFILE_OK',
            'reason': '',
            'log': 'fixed'
          };
        case 'testFixedTransfer308':
          expect(call.arguments, isNull);
          return {
            'status': 'fixed_wine_disk_ok',
            'userGameExecuted': false,
            'controlsVerified': false,
            'phases': 'PF308_ANDROID_FIXED_WINE_DISK_OK',
            'reason': '',
            'log': 'fixed test'
          };
        case 'settings':
          expect(call.arguments, {'id': '1', 'name': 'renamed', 'cpu': 8, 'ram': 3072, 'resolution': '1280x720'});
          records[0]['name'] = 'renamed';
          return records[0];
        case 'remove':
          expect(call.arguments, {'id': '1'});
          records.clear();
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
        home: Scaffold(
            body: Directionality(
          textDirection: locale.languageCode == 'ar'
              ? TextDirection.rtl
              : TextDirection.ltr,
          child: GameLibraryScreen(locale: locale),
        )),
      );

  Future<void> details(WidgetTester tester) async {
    final button = find.text('Advanced & details');
    await tester.ensureVisible(button);
    await tester.tap(button);
    await tester.pumpAndSettle();
  }

  Future<void> diagnostics(WidgetTester tester) async {
    expect(find.text('Test Wine 11 disk connection'), findsNothing);
    final state = tester.state<GameLibraryScreenState>(find.byType(GameLibraryScreen));
    state.openFixedDiagnostics();
    await tester.pumpAndSettle();
  }

  testWidgets(
      'folder picker adds an actual library record; verify calls native',
      (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Choose game folder'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('bin/game.exe'));
    await tester.pumpAndSettle();
    expect(
        calls,
        containsAllInOrder(
            ['list', 'pickFolder', 'add', 'list', 'cancelSelection']));
    expect(find.text('game'), findsOneWidget);
    await details(tester);
    await tester.ensureVisible(find.text('Verify file'));
    await tester.tap(find.text('Verify file'));
    await tester.pumpAndSettle();
    expect(calls, contains('verify'));
    expect(
        find.text('Launch routes are experimental; game compatibility is not certified.'),
        findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    expect(find.text('game'), findsOneWidget);
  });

  testWidgets(
      'preparation calls native, reports staged not executed and clears cache',
      (tester) async {
    records.add({
      'id': '1',
      'name': 'game',
      'path': 'bin/game.exe',
      'architecture': 'x86_64',
      'folder': true,
      'cpu': 8,
      'ram': 3072,
      'resolution': '1280x720'
    });
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await details(tester);
    await tester.ensureVisible(find.text('Prepare game files'));
    await tester.tap(find.text('Prepare game files'));
    await tester.pumpAndSettle();
    expect(calls, contains('prepare'));
    expect(find.text('Game files staged'), findsOneWidget);
    expect(find.textContaining('Wine has not started'), findsOneWidget);
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    await details(tester);
    await tester.ensureVisible(find.text('Create game disk'));
    await tester.tap(find.text('Create game disk'));
    await tester.pumpAndSettle();
    expect(calls, contains('buildGuestDisk'));
    expect(find.text('Game disk created'), findsOneWidget);
    expect(find.textContaining('Wine session config prepared'), findsOneWidget);
    expect(find.textContaining('game has not started'), findsOneWidget);
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    await details(tester);
    await tester.ensureVisible(find.text('Clear temporary copy'));
    await tester.tap(find.text('Clear temporary copy'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Clear'));
    await tester.pumpAndSettle();
    expect(calls, contains('discardPrepared'));
    expect(find.text('game'), findsOneWidget);
  });

  testWidgets('Arabic file picker cancellation leaves library unchanged',
      (tester) async {
    await tester.pumpWidget(app(const Locale('ar')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('اختيار EXE'));
    await tester.pumpAndSettle();
    expect(calls, contains('pickExe'));
    expect(calls, isNot(contains('add')));
    expect(find.text('مكتبتك فارغة حاليا'), findsOneWidget);
    expect(Directionality.of(tester.element(find.text('مكتبة الألعاب'))),
        TextDirection.rtl);
  });

  testWidgets('fixed disk test calls native without game and reports scope',
      (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await diagnostics(tester);
    await tester.tap(find.text('Test Wine 11 disk connection'));
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedTransfer308'));
    expect(find.text('Fixed Wine disk test passed'), findsOneWidget, reason: tester.widgetList<Text>(find.byType(Text)).map((w)=>w.data).join(' | '));
    expect(find.textContaining('Your game was not run'), findsOneWidget);
  });

  testWidgets('fixed profile sends only reviewed CPU selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await diagnostics(tester);
    final target = find.text('Test Wine direct scratch: 4 cores');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget, reason: tester.widgetList<Text>(find.byType(Text)).map((w)=>w.data).join(' | '));
  });

  testWidgets('large data diagnostic sends its fixed selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await diagnostics(tester);
    final target = find.text('Test Wine large game data');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget, reason: tester.widgetList<Text>(find.byType(Text)).map((w)=>w.data).join(' | '));
  });

  testWidgets('variable session diagnostic root selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await diagnostics(tester);
    final target = find.text('Test Wine session root');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget, reason: tester.widgetList<Text>(find.byType(Text)).map((w)=>w.data).join(' | '));
  });
  testWidgets('variable session diagnostic nested selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await diagnostics(tester);
    final target = find.text('Test Wine session nested');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget, reason: tester.widgetList<Text>(find.byType(Text)).map((w)=>w.data).join(' | '));
  });

  for (final status in [0, 23]) {
    testWidgets('generic fixed process exit $status', (tester) async {
      await tester.pumpWidget(app(const Locale('en')));
      await tester.pumpAndSettle();
      await diagnostics(tester);
      final target = find.text('Test Wine process exit $status');
      await tester.ensureVisible(target);
      await tester.tap(target);
      await tester.pumpAndSettle();
      expect(calls, contains('testFixedProfile309'));
      expect(find.text('Fixed Wine profile passed'), findsOneWidget, reason: tester.widgetList<Text>(find.byType(Text)).map((w)=>w.data).join(' | '));
    });
  }

  testWidgets('verify prepared session remains non executing', (tester) async {
    records.add({
      'id': '1',
      'name': 'game',
      'path': 'bin/game.exe',
      'architecture': 'x86_64',
      'folder': true,
      'cpu': 8,
      'ram': 3072,
      'resolution': '1280x720'
    });
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await details(tester);
    final target = find.text('Verify prepared session');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('validatePreparedSession'));
    expect(find.text('Prepared session verified'), findsOneWidget);
    expect(find.textContaining('Game not started'), findsOneWidget);
  });

  testWidgets('explicit library launch reports process exit, not gameplay',
      (tester) async {
    records.add({
      'id': '1',
      'name': 'game',
      'path': 'bin/game.exe',
      'architecture': 'x86_64',
      'folder': true,
      'cpu': 8,
      'ram': 3072,
      'resolution': '1280x720'
    });
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await details(tester);
    final target = find.text('Experimental launch');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('launchPreparedGame317'));
    expect(find.text('Wine session completed'), findsOneWidget);
    expect(find.textContaining('Experimental Wine session. Exit code: 23'),
        findsOneWidget);
  });
  testWidgets('Saved-only preferences and destructive confirmations preserve source', (tester) async {
    records.add({'id':'1','name':'game','path':'bin/game.exe','architecture':'x86_64','folder':true,'cpu':8,'ram':3072,'resolution':'1280x720'});
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await details(tester);
    await tester.ensureVisible(find.text('Settings'));
    await tester.tap(find.text('Settings'));
    await tester.pumpAndSettle();
    expect(find.text('vCPU (saved only)'), findsOneWidget);
    expect(find.text('RAM (MiB, saved only)'), findsOneWidget);
    expect(find.text('Resolution (saved only)'), findsOneWidget);
    await tester.enterText(find.descendant(of: find.byType(AlertDialog), matching: find.byType(TextField)), 'renamed');
    await tester.ensureVisible(find.text('Save'));
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(calls, contains('settings'));
    expect(find.text('renamed'), findsOneWidget);
    await details(tester);
    await tester.ensureVisible(find.text('Clear temporary copy'));
    await tester.tap(find.text('Clear temporary copy'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(calls, isNot(contains('discardPrepared')));
    await details(tester);
    await tester.ensureVisible(find.text('Remove'));
    await tester.tap(find.text('Remove'));
    await tester.pumpAndSettle();
    expect(find.text('Original game files will not be deleted.'), findsOneWidget);
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(calls, isNot(contains('remove')));
    await details(tester);
    await tester.ensureVisible(find.text('Remove'));
    await tester.tap(find.text('Remove'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Remove'));
    await tester.pumpAndSettle();
    expect(calls.where((c) => c == 'remove').length, 1);
    expect(find.text('Your library is empty'), findsOneWidget);
    expect(calls.any((c) => c.startsWith('launch')), isFalse);
  });
}
