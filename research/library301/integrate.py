from pathlib import Path

p = Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s = p.read_text()
def once(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
once("class MainActivity : FlutterActivity() {", """class MainActivity : FlutterActivity() {
    private val gameLibrary301 by lazy { GameLibrary301(this) }""")
once("        super.onActivityResult(requestCode, resultCode, data)", """        super.onActivityResult(requestCode, resultCode, data)
        if (gameLibrary301.onActivityResult(requestCode, resultCode, data)) return""")
once("        super.configureFlutterEngine(flutterEngine)", """        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, GameLibrary301.CHANNEL)
            .setMethodCallHandler { call, result -> gameLibrary301.handle(call, result) }""")
p.write_text(s)
