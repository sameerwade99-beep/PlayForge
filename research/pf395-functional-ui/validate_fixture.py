#!/usr/bin/env python3
"""Independent fixture reconstruction from pinned sources and authenticated original compile artifacts."""
import pathlib, hashlib, zipfile, sys
root, files, candidate = map(pathlib.Path, sys.argv[1:])
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
def exact(name,digest,size=None):
    b=(files/name).read_bytes()
    assert sha(b)==digest,(name,sha(b))
    if size is not None: assert len(b)==size
    print(name,sha(b))
    return b
def git_blob(name,digest):
    b=(files/name).read_bytes(); assert blob(b)==digest,(name,blob(b)); print(name,blob(b)); return b
home=root/"lib/features/home/presentation/home_screen.dart"
base=home.read_bytes()
assert blob(base)=="3cc8f5d50aa971b49e14ffd78735657c46772e1c"
old=base.decode()
# Exact PF355 branding generator, followed by PF301 shell replacement (never manufactured from candidate output).
old=one(old,"        children: [\n          Container(\n            padding: const EdgeInsets.all(22),","""        children: [
ClipRRect(
  borderRadius: BorderRadius.circular(24),
  child: AspectRatio(
    aspectRatio: 2,
    child: Image.asset(
      'assets/branding/cover.png',
      fit: BoxFit.contain,
      semanticLabel: t('غلاف PlayForge', 'PlayForge cover'),
    ),
  ),
),
const SizedBox(height: 16),
Container(
  padding: const EdgeInsets.all(22),""")
old=one(old,"Widget _dashboard() => ListView(\n","Widget _dashboard() => ListView(\n        key: const ValueKey('playforge-home-list'),\n")
reviewed=git_blob("home301.dart","0fe97188e8fbc1a5620cb6df7dad542b1a325a0b").decode()
def shell(s): return s[s.index("class _HomeScreenState extends State<HomeScreen>"):s.index("  Widget _dashboard()")]
home.write_text(one(old,shell(old),shell(reviewed)))
settings=root/"lib/features/settings/presentation/settings_screen.dart"
settings.write_bytes(git_blob("settings301.dart","b1d78cd48a9c70770251140ba693a19264e94932"))
# The only changed Flutter library source from authenticated PF355 compiler input.
import io
with zipfile.ZipFile(io.BytesIO(exact("pf355.zip","1a5348168140ee8afca51904272555bdd3511b9e735314643ff40695744466ea",909773))) as z:
    b=z.read("lib/features/library/presentation/game_library_screen.dart")
    assert sha(b)=="0c33811f256e76bd0e169e0cf7ccd316c82ddda493b306983fa676c08be27079"
    (root/"lib/features/library/presentation/game_library_screen.dart").write_bytes(b)
(root/"lib/features/library/presentation/library_live_328.dart").write_bytes(git_blob("live330.dart","2b0b8da60b401c7d39a2d3e3db3391d1d815a5cd"))
with zipfile.ZipFile(io.BytesIO(exact("pf394.zip","3892e0fef344d94bf89297f08803aa2cee9326fd1f61063924f96c172ba93028",226263))) as z:
    b=z.read("generated-kotlin/MainActivity.kt")
    assert sha(b)=="969ebe7751a2086ccff09d8d95ae01aceeac5204703b1a63505bce0653a01589"
    main=root/"android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt"
    main.parent.mkdir(parents=True,exist_ok=True); main.write_bytes(b)
with zipfile.ZipFile(io.BytesIO(exact("branding.zip","1cfda9351c8b1b3a261ce656479cca5e591edc603f8b11b0c6db2cb6034b05bd"))) as z:
    b=z.read("cover.png"); assert sha(b)=="72a1c0afec17ae2862dfc1c45ad48fa45d10ec0b89e244d2a9cc054a054c3d9d"
    cover=root/"assets/branding/cover.png"; cover.parent.mkdir(parents=True,exist_ok=True); cover.write_bytes(b)
p=root/"pubspec.yaml"
s=p.read_text()
s=one(s,"  uses-material-design: true","  uses-material-design: true\n  assets:\n    - assets/branding/cover.png")
# Exact package versions observed in original compiler log; no inferred upgrades.
s=one(s,"material_ui: ^1.0.0","material_ui: 1.14.0")
s=one(s,"intl: ^0.20.3","intl: 0.20.3")
p.write_text(s)
(root/"test/engine_options_test.dart").write_bytes(git_blob("engine_options_test.dart","ac086a05597f05e197cd0b3477104c342288134e"))
# Narrow Home navigation compatibility test as replayed by PF355/PF301.
p=root/"test/widget_test.dart"
s=p.read_text()
s=one(s,"import 'package:flutter_test/flutter_test.dart';","import 'package:flutter_test/flutter_test.dart';\nimport 'package:material_ui/material_ui.dart';")
s=one(s,"    expect(find.text('PLAYFORGE'), findsOneWidget);","""    expect(find.text('PLAYFORGE'), findsOneWidget);
    expect(find.byWidgetPredicate((widget) =>
        widget is Image && widget.semanticLabel == 'غلاف PlayForge'), findsOneWidget);""")
s=one(s,"    expect(find.text('لغة التطبيق'), findsOneWidget);","""    expect(find.text('الأزرار الافتراضية'), findsWidgets);
    await tester.tap(find.text('عام'));
    await tester.pumpAndSettle();
    expect(find.text('لغة التطبيق'), findsOneWidget);""")
s=one(s,"    await tester.tap(find.text('بيئة التشغيل'));","""    final runtime = find.text('بيئة التشغيل');
    final homeScroll = find.descendant(
      of: find.byKey(const ValueKey('playforge-home-list')),
      matching: find.byType(Scrollable),
    );
    expect(homeScroll, findsOneWidget);
    await tester.scrollUntilVisible(runtime, 160, scrollable: homeScroll);
    await tester.ensureVisible(runtime);
    await tester.pumpAndSettle();
    expect(runtime.hitTestable(), findsOneWidget);
    await tester.tap(runtime);""")
# Exact original library-305.sh mock injection, keeping pre-existing shell test deterministic.
if "import 'package:flutter/services.dart';" not in s:
    s="import 'package:flutter/services.dart';\n"+s
s=one(s,"void main() {", """void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const libraryChannel = MethodChannel('com.playforge/library301');
  setUp(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(libraryChannel, (call) async {
      if (call.method == 'list') {
        return <Map<String, dynamic>>[];
      }
      throw PlatformException(code: 'UNEXPECTED_LIBRARY_CALL', message: call.method);
    });
  });
  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(libraryChannel, null);
  });
""")
p.write_text(s)
print("PF395_AUTHENTICATED_SCOPE_INPUTS_OK")
