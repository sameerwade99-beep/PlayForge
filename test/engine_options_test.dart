import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:playforge/features/settings/presentation/settings_screen.dart';

void main() {
  const channel = MethodChannel('com.playforge/engine-options');
  final binding = TestWidgetsFlutterBinding.ensureInitialized();
  int layout = 0;
  var history = <int>[];
  setUp(() {
    layout = 0;
    history = [];
    binding.defaultBinaryMessenger.setMockMethodCallHandler(channel,
        (call) async {
      if (call.method == 'device')
        return {
          'pads': ['Test pad'],
          'free': 1073741824,
          'features': [true, false, true, true]
        };
      if (call.method == 'save') {
        history = [layout, ...history];
        layout = call.arguments as int;
      }
      return {'layout': layout, 'history': history};
    });
  });
  tearDown(() =>
      binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, null));

  Widget app({bool ar = false, VoidCallback? engines}) => MaterialApp(
      home: Scaffold(
          body: Directionality(
              textDirection: ar ? TextDirection.rtl : TextDirection.ltr,
              child: SettingsScreen(
                  locale: Locale(ar ? 'ar' : 'en'),
                  onLocaleChanged: (_) {},
                  onClose: () {},
                  onEngines: engines ?? () {}))));

  Future<void> size(WidgetTester tester, Size dimensions) async {
    await tester.binding.setSurfaceSize(dimensions);
    addTearDown(() => tester.binding.setSurfaceSize(null));
  }

  testWidgets('Landscape options save, reopen, preview and restore',
      (tester) async {
    await size(tester, const Size(1280, 906));
    await tester.pumpWidget(app());
    await tester.pumpAndSettle();
    expect(tester.getCenter(find.text('Input')).dx,
        lessThan(tester.getCenter(find.text('Buttons and layout')).dx));
    expect(find.text('Test pad'), findsOneWidget);
    await tester.tap(find.text('Enable virtual buttons'));
    await tester.pumpAndSettle();
    expect(layout, 2);
    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pumpAndSettle();
    await tester.pumpWidget(app());
    await tester.pumpAndSettle();
    await tester.tap(find.text('Buttons and layout'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('A'));
    await tester.pumpAndSettle();
    expect(find.text('A'), findsNWidgets(2));
    await tester.tap(find.text('Controller compatibility mode'));
    await tester.pumpAndSettle();
    expect(layout, 3);
    await tester.sendKeyEvent(LogicalKeyboardKey.keyW);
    await tester.pumpAndSettle();
    expect(find.text('↑'), findsNWidgets(2));
    await tester.tap(find.text('Recommended'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Apply'));
    await tester.pumpAndSettle();
    expect(layout, 0);
    await tester.tap(find.text('Save History'));
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('Compatibility mode').first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Apply'));
    await tester.pumpAndSettle();
    expect(layout, 3);
  });

  testWidgets('Arabic layout mirrors and categories open', (tester) async {
    await size(tester, const Size(900, 640));
    var entered = false;
    await tester.pumpWidget(app(ar: true, engines: () => entered = true));
    await tester.pumpAndSettle();
    expect(tester.getCenter(find.text('الإدخال')).dx,
        greaterThan(tester.getCenter(find.text('الأزرار والتخطيط')).dx));
    for (final category in [
      'عام',
      'الحاوية',
      'الرسوميات',
      'التوافق',
      'الإضافات',
      'سجل الحفظ',
      'المكونات',
      'خيارات المطوّر'
    ]) {
      await tester.tap(find.text(category));
      await tester.pumpAndSettle();
      expect(find.text(category), findsNWidgets(2));
      expect(tester.takeException(), isNull);
    }
    await tester.tap(find.text('اختبارات المحرك وتقاريره'));
    await tester.pumpAndSettle();
    expect(entered, isTrue);
  });

  testWidgets('Narrow view switches categories', (tester) async {
    await size(tester, const Size(320, 540));
    await tester.pumpWidget(app());
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButton<int>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('General').last);
    await tester.pumpAndSettle();
    expect(find.text('App language'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
