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

  Future<void> mount(WidgetTester tester, bool folder, {bool incompatible=false}) async {
    calls.clear();
    tester.view.physicalSize = const Size(800, 600);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    messenger.setMockMethodCallHandler(channel, (call) async {
      calls.add(call);
      if (call.method == 'list') {
        return [
          <String, dynamic>{
            'id': 'fixture-id',
            'name': 'Known direct fixture',
            'path': 'sample.exe',
            'architecture': 'x86-64',
            'folder': folder,
            'ram': incompatible ? 4096 : 3072,
            'cpu': incompatible ? 4 : 8,
            'resolution': incompatible ? '1920x1080' : '1280x720',
          }
        ];
      }
      if (call.method == 'launchDirectGame355') {
        return <String, dynamic>{'status': 'cancelled'};
      }
      if (call.method == 'libraryLive328Poll') return null;
      throw PlatformException(code: 'UNEXPECTED', message: call.method);
    });
    await tester.pumpWidget(const MaterialApp(
        home: Scaffold(body: GameLibraryScreen(locale: Locale('en')))));
    await tester.pumpAndSettle();
  }

  testWidgets('PF355 folder direct launch is separate and never prepares disk',
      (tester) async {
    await mount(tester, true);
    expect(find.text('Experimental VirGL launch'), findsNothing);
    final target = find.byKey(const ValueKey('pf355-direct-fixture-id'));
    await tester.ensureVisible(target);
    await tester.pumpAndSettle();
    expect(target.hitTestable(), findsOneWidget);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls.where((c) => c.method == 'launchDirectGame355').single.arguments,
        {'id': 'fixture-id'});
    expect(calls.any((c) => c.method == 'buildGuestDisk' ||
        c.method == 'prepareGame' || c.method == 'launchAcceleratedGame353' ||
        c.method == 'launchPreparedGame317'), isFalse);
  });

  testWidgets('PF355 single executable retains existing controls only',
      (tester) async {
    await mount(tester, false);
    expect(find.byKey(const ValueKey('pf355-direct-fixture-id')), findsNothing);
    await tester.tap(find.text('Advanced & details'));
    await tester.pumpAndSettle();
    expect(find.text('Experimental VirGL launch'), findsOneWidget);
  });

  testWidgets('Saved incompatible prepared profile never modifies direct command or row', (tester) async {
    await mount(tester,true,incompatible:true);
    final direct=find.byKey(const ValueKey('pf355-direct-fixture-id'));
    expect(tester.widget<FilledButton>(direct).onPressed,isNotNull);
    expect(find.textContaining('Direct route: 8 vCPU / 4096 MiB'),findsOneWidget);
    await tester.ensureVisible(direct);
    await tester.tap(direct);
    await tester.pumpAndSettle();
    expect(calls.where((c)=>c.method=='launchDirectGame355').single.arguments,{'id':'fixture-id'});
    expect(calls.any((c)=>['settings','prepare','buildGuestDisk','discardPrepared','launchPreparedGame317','launchAcceleratedGame353'].contains(c.method)),isFalse);
  });
}
