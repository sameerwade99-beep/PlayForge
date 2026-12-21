import 'dart:async';
import 'dart:convert';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:playforge/features/library/presentation/library_live_328.dart';

void main() {
  testWidgets('329 fullscreen viewport, real typed controls and stale tap guard', (tester) async {
    await tester.binding.setSurfaceSize(const Size(480, 320));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    const channel = MethodChannel('playforge/library329-test');
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    final calls = <MethodCall>[];
    final completion = Completer<Map<String, dynamic>?>();
    var clicked = false;
    final png = base64Decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC');
    messenger.setMockMethodCallHandler(channel, (call) async {
      calls.add(call);
      if (call.method == 'libraryLive328Poll') {
        return <String, dynamic>{
          'token': 12, 'ready': true, 'pending': false,
          'sequence': 1, 'frames': 1, 'tapAcks': clicked ? 1 : 0,
          'notice': 'frame verified', 'commandsRemaining': 510,
          'canTap': !clicked, 'canRefresh': true, 'awaitingFresh': clicked,
          if (call.arguments['after'] == 0) 'png': png,
        };
      }
      if (call.method == 'libraryLive328Tap') { clicked = true; return true; }
      if (call.method == 'libraryLive328Stop') { return false; }
      throw MissingPluginException(call.method);
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));
    await tester.pumpWidget(MaterialApp(home: Builder(builder: (context) {
      return Scaffold(body: TextButton(onPressed: () {
        showDialog<void>(context: context, barrierDismissible: false, builder: (_) =>
          LibraryLive328Dialog(channel: channel, completion: completion.future,
            translate: (_, english) => english));
      }, child: const Text('open')));
    })));
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(find.text('Commands left: 510'), findsOneWidget);
    final viewport = find.byKey(const Key('library329-viewport'));
    final size = tester.getSize(viewport);
    expect(size.width / size.height, closeTo(16/9, 0.001));
    await tester.tap(find.text('Normal sampling: 10s'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    await tester.pumpAndSettle();
    expect(calls.last.arguments['fast'], true);
    await tester.tap(find.text('Refresh sample'));
    await tester.pumpAndSettle();
    expect(calls.any((c) => c.method == 'libraryLive328Poll' && c.arguments['refresh'] == true), isTrue);
    await tester.tap(viewport);
    await tester.pumpAndSettle();
    final tap = calls.singleWhere((c) => c.method == 'libraryLive328Tap');
    expect(tap.arguments['sequence'], 1);
    expect(tap.arguments['token'], 12);
    expect(tap.arguments['x'], inInclusiveRange(127,128));
    expect(tap.arguments['y'], inInclusiveRange(71,72));
    await tester.tap(viewport);
    await tester.pump();
    expect(calls.where((c) => c.method == 'libraryLive328Tap'), hasLength(1));
    await tester.tap(find.text('Stop session'));
    await tester.pump();
    expect(find.text('Stop unavailable'), findsOneWidget);
    expect(tester.takeException(), isNull);
    completion.complete(null);
    await tester.pumpAndSettle();
    expect(find.text('open'), findsOneWidget);
  });
}
