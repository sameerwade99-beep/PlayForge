import 'package:flutter_test/flutter_test.dart';
import 'package:playforge/app/playforge_app.dart';

void main() {
  testWidgets('PlayForge launches with Arabic home screen', (tester) async {
    await tester.pumpWidget(const PlayForgeApp());
    await tester.pumpAndSettle();

    expect(find.text('PLAYFORGE'), findsOneWidget);
    expect(find.text('مرحباً بك في PlayForge'), findsOneWidget);
  });
}
