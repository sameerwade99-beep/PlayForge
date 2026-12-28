import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:playforge/features/library/presentation/game_library_screen.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.playforge/library301');
  final messenger =
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
  final calls = <MethodCall>[];
  tearDown(() => messenger.setMockMethodCallHandler(channel, null));

  Future<void> mount(WidgetTester tester, {required bool imported}) async {
    calls.clear();
    tester.view.physicalSize = const Size(800, 600);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    messenger.setMockMethodCallHandler(channel, (call) async {
      calls.add(call);
      if (call.method == 'list') {
        return imported
            ? [
                <String, dynamic>{
                  'id': 'fixture-id',
                  'name': 'Known imported fixture',
                  'path': 'sample.exe',
                  'architecture': 'x86-64',
                  'folder': true,
                  'ram': 3072,
                  'cpu': 8,
                  'resolution': '1280x720',
                }
              ]
            : <Map<String, dynamic>>[];
      }
      if (call.method == 'testAccelerated353' ||
          call.method == 'launchAcceleratedGame353') {
        return <String, dynamic>{'status': 'cancelled'};
      }
      if (call.method == 'libraryLive328Poll') return null;
      throw PlatformException(code: 'UNEXPECTED', message: call.method);
    });
    await tester.pumpWidget(const MaterialApp(
        home: Scaffold(body: GameLibraryScreen(locale: Locale('en')))));
    await tester.pumpAndSettle();
  }

  Future<void> reveal(WidgetTester tester, Finder target) async {
    await tester.ensureVisible(target);
    await tester.pumpAndSettle();
    expect(target.hitTestable(), findsOneWidget);
  }

  testWidgets('PF353 fixed GPU test remains accessible after legacy controls',
      (tester) async {
    await mount(tester, imported: false);
    expect(find.text('Test Wine session root'), findsNothing);
    tester.state<GameLibraryScreenState>(find.byType(GameLibraryScreen)).openFixedDiagnostics();
    await tester.pumpAndSettle();
    expect(find.text('Test Wine session root'), findsOneWidget);
    final card = find.byKey(const ValueKey('pf353-fixed-gpu-test'));
    await reveal(tester, card);
    final target = find.text('PF353 Windows GPU window test');
    expect(target.hitTestable(), findsOneWidget);
    await tester.tap(target);
    await tester.pumpAndSettle();
    final run = calls.where((c) => c.method == 'testAccelerated353').single;
    expect(run.arguments, isNull);
    expect(calls.any((c) => c.method == 'launchPreparedGame317'), isFalse);
  });

  testWidgets('PF353 imported VirGL control is separate from software launch',
      (tester) async {
    await mount(tester, imported: true);
    await tester.tap(find.text('Advanced & details'));
    await tester.pumpAndSettle();
    expect(find.text('Experimental launch'), findsOneWidget);
    final target = find.text('Experimental VirGL launch');
    await reveal(tester, target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    final run =
        calls.where((c) => c.method == 'launchAcceleratedGame353').single;
    expect(run.arguments, {'id': 'fixture-id'});
    expect(calls.any((c) => c.method == 'launchPreparedGame317'), isFalse);
  });
}
