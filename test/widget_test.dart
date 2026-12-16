import 'package:flutter_test/flutter_test.dart';
import 'package:playforge/app/playforge_app.dart';

void main() {
  testWidgets('PlayForge launches with Arabic home screen', (tester) async {
    await tester.pumpWidget(const PlayForgeApp());
    await tester.pumpAndSettle();

    expect(find.text('PLAYFORGE'), findsOneWidget);
    expect(find.text('مرحباً بك في PlayForge'), findsOneWidget);
    await tester.tap(find.byTooltip('الإعدادات'));
    await tester.pumpAndSettle();
    expect(find.text('الأزرار الافتراضية'), findsWidgets);
    await tester.tap(find.text('عام'));
    await tester.pumpAndSettle();
    expect(find.text('لغة التطبيق'), findsOneWidget);
    await tester.tap(find.byTooltip('إغلاق الإعدادات'));
    await tester.pumpAndSettle();
    expect(find.text('مرحباً بك في PlayForge'), findsOneWidget);
    await tester.tap(find.text('بيئة التشغيل'));
    await tester.pumpAndSettle();
    expect(find.text('مركز المحركات'), findsOneWidget);
  });
}
