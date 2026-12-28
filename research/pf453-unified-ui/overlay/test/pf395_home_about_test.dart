import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:playforge/features/home/presentation/home_screen.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const library = MethodChannel('com.playforge/library301');
  const settings = MethodChannel('com.playforge/settings');
  const engines = MethodChannel('com.playforge/engine-options');
  final calls = <String>[];
  final longName = List.filled(20, 'Long game name').join(' ');
  var busy = false;
  setUp(() {
    calls.clear();
    busy = false;
    final messenger =
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    messenger.setMockMethodCallHandler(library, (call) async {
      calls.add(call.method);
      if (call.method == 'list') {
        if (busy) {
          throw PlatformException(code: 'BUSY');
        }
        return [
          for (final name in ['First', 'Second', 'Third', longName])
            {
              'id': name,
              'name': name,
              'folder': true,
              'path': 'game.exe',
              'cpu': 8,
              'ram': 3072,
              'resolution': '1280x720',
              'architecture': 'x64',
            },
        ];
      }
      if (call.method == 'pickFolder') {
        return <String>[];
      }
      return null;
    });
    messenger.setMockMethodCallHandler(settings, (call) async {
      calls.add(call.method);
      if (call.method == 'getInstalledVersion') {
        return {'name': '0.1.0', 'code': 395};
      }
      if (call.method == 'openDeveloperLink') {
        calls.add(call.arguments as String);
        return true;
      }
      if (call.method == 'openUpdateCenter') {
        return true;
      }
      return null;
    });
    messenger.setMockMethodCallHandler(
      engines,
      (_) async => {'layout': 0, 'history': <int>[], 'pads': <String>[]},
    );
  });
  tearDown(() {
    final messenger =
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    for (final c in [library, settings, engines]) {
      messenger.setMockMethodCallHandler(c, null);
    }
  });
  Future<void> mount(WidgetTester tester, Size size, String locale) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      MaterialApp(
        home: HomeScreen(locale: Locale(locale), onLocaleChanged: (_) {}),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('Landscape compact dashboard and last three records', (
    tester,
  ) async {
    await mount(tester, const Size(1280, 720), 'en');
    expect(
      tester.getSize(find.byKey(const ValueKey('home-compact-header'))).height,
      lessThanOrEqualTo(144),
    );
    expect(find.text('Recently added'), findsOneWidget);
    expect(find.text(longName), findsOneWidget);
    expect(find.text('First'), findsNothing);
    expect(tester.takeException(), isNull);
    await tester.tap(find.byKey(const ValueKey('home-add')));
    await tester.pumpAndSettle();
    expect(calls.where((c) => c == 'pickFolder').length, 1);
    expect(calls.where((c) => c == 'add'), isEmpty);
    expect(find.text('Choose game folder'), findsOneWidget);
  });
  testWidgets('BUSY is not empty and preserves Arabic direction', (
    tester,
  ) async {
    busy = true;
    await mount(tester, const Size(320, 640), 'ar');
    expect(
      Directionality.of(
        tester.element(find.byKey(const ValueKey('home-compact-header'))),
      ),
      TextDirection.rtl,
    );
    await tester.scrollUntilVisible(
      find.text('تعذر تحديث المكتبة — آخر قائمة مؤكدة'),
      150,
      scrollable: find.descendant(
        of: find.byKey(const ValueKey('playforge-home-list')),
        matching: find.byType(Scrollable),
      ),
    );
    expect(find.text('لا توجد ألعاب مضافة بعد'), findsNothing);
    expect(tester.takeException(), isNull);
  });
  testWidgets('About has installed version and explicit developer actions', (
    tester,
  ) async {
    await mount(tester, const Size(1280, 720), 'en');
    await tester.tap(find.byKey(const ValueKey('home-update')));
    await tester.pumpAndSettle();
    expect(calls.where((c) => c == 'openUpdateCenter').length, 1);
    await tester.tap(find.byKey(const ValueKey('home-about')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('about-page')), findsOneWidget);
    expect(find.text('0.1.0 • 395'), findsOneWidget);
    expect(find.text('Developer: Ahmed Qteshat'), findsOneWidget);
    await tester.ensureVisible(find.byKey(const ValueKey('about-instagram')));
    await tester.tap(find.byKey(const ValueKey('about-instagram')));
    await tester.pumpAndSettle();
    expect(calls.where((c) => c == 'instagram').length, 1);
    expect(calls.where((c) => c == 'facebook'), isEmpty);
    await tester.tap(find.byKey(const ValueKey('about-facebook')));
    await tester.pumpAndSettle();
    expect(calls.where((c) => c == 'facebook').length, 1);
    expect(tester.takeException(), isNull);
  });
  testWidgets('Developer route keeps fixed diagnostics outside Games; engine overview is explicit', (tester) async {
    await mount(tester, const Size(1280, 720), 'en');
    await tester.tap(find.byKey(const ValueKey('home-library')));
    await tester.pumpAndSettle();
    expect(find.text('PF353 Windows GPU window test'), findsNothing);
    await tester.enterText(find.byKey(const ValueKey('library-search')), 'Second');
    await tester.pumpAndSettle();
    expect(find.byWidgetPredicate((w) => w is Text && w.data == 'Second'), findsOneWidget);
    expect(find.text('First'), findsNothing);
    await tester.tap(find.byTooltip('Settings'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Developer options'));
    await tester.tap(find.text('Developer options'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Fixed game and CPU diagnostics'));
    await tester.pumpAndSettle();
    expect(find.text('Fixed developer diagnostics'), findsOneWidget);
    expect(find.byKey(const ValueKey('pf353-fixed-gpu-test')), findsOneWidget);
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Engine tests and reports'));
    await tester.pumpAndSettle();
    expect(find.text('Engine tests and reports'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Phone RTL long game search, empty matches and game card', (tester) async {
    await mount(tester, const Size(320, 640), 'ar');
    await tester.ensureVisible(find.byKey(const ValueKey('home-library')));
    await tester.tap(find.byKey(const ValueKey('home-library')));
    await tester.pumpAndSettle();
    final search = find.byKey(const ValueKey('library-search'));
    await tester.enterText(search, 'Long game');
    await tester.pumpAndSettle();
    expect(find.text(longName), findsOneWidget);
    expect(Directionality.of(tester.element(search)), TextDirection.rtl);
    await tester.enterText(search, 'absent');
    await tester.pumpAndSettle();
    expect(find.text('لا توجد نتائج مطابقة'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
