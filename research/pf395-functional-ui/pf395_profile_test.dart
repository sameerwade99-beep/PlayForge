import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:playforge/features/library/presentation/game_library_screen.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.playforge/library301');
  final calls = <MethodCall>[];
  Map<String,dynamic> row = {};
  setUp(() {
    calls.clear();
    row = {'id':'game-a','name':'GTA test record','path':'game.exe','folder':true,
      'cpu':4,'ram':4096,'resolution':'1920x1080','architecture':'x64'};
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel,(call) async {
      calls.add(call);
      if (call.method == 'list') { return [row]; }
      if (call.method == 'settings') {
        row = {...row,...Map<String,dynamic>.from(call.arguments as Map)};
        return row;
      }
      throw PlatformException(code:'UNEXPECTED',message:call.method);
    });
  });
  tearDown(() => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel,null));
  Future<void> mount(WidgetTester tester, String lang) async {
    tester.view.physicalSize = const Size(1280,800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: GameLibraryScreen(locale:Locale(lang)))));
    await tester.pumpAndSettle();
    final control = find.byKey(const ValueKey('pf395-profile-settings-game-a'));
    await tester.scrollUntilVisible(control,200,scrollable: find.byType(Scrollable).first);
    await tester.ensureVisible(control);
    await tester.tap(control);
    await tester.pumpAndSettle();
  }
  testWidgets('stored profile is not a runtime override; Cancel preserves values', (tester) async {
    await mount(tester,'en');
    final dialog = find.byType(AlertDialog);
    expect(find.descendant(of:dialog,matching:find.textContaining('fixed 8 vCPU · 4096 MiB RAM')),findsOneWidget);
    expect(find.descendant(of:dialog,matching:find.textContaining('required 8 vCPU · 3072 MiB RAM')),findsOneWidget);
    expect(find.descendant(of:dialog,matching:find.text('Saved values: 4 vCPU · 4096 MiB · 1920x1080')),findsOneWidget);
    expect(find.descendant(of:dialog,matching:find.byType(DropdownButtonFormField<int>)),findsNothing);
    final preset = find.byKey(const ValueKey('pf395-use-prepared-profile'));
    await tester.ensureVisible(preset);
    await tester.tap(preset);
    await tester.pumpAndSettle();
    expect(find.descendant(of:dialog,matching:find.text('Saved values: 8 vCPU · 3072 MiB · 1280x720')),findsOneWidget);
    await tester.tap(find.text('Cancel').last);
    await tester.pumpAndSettle();
    expect(calls.where((c)=>c.method=='settings'),isEmpty);
    expect(row['cpu'],4);
    expect(tester.takeException(),isNull);
  });
  testWidgets('required prepared preset saves exact existing channel arguments', (tester) async {
    await mount(tester,'ar');
    final preset = find.byKey(const ValueKey('pf395-use-prepared-profile'));
    await tester.ensureVisible(preset);
    await tester.tap(preset);
    await tester.pumpAndSettle();
    expect(find.text('القيم المحفوظة: 8 vCPU · 3072 MiB · 1280x720'),findsOneWidget);
    await tester.tap(find.text('حفظ').last);
    await tester.pumpAndSettle();
    final request = calls.singleWhere((c)=>c.method=='settings');
    expect(request.arguments,{'id':'game-a','name':'GTA test record','cpu':8,'ram':3072,'resolution':'1280x720'});
    expect(calls.where((c)=>c.method.startsWith('launch')),isEmpty);
    expect(tester.takeException(),isNull);
  });
}
