from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt")
s=p.read_text()
a='session?.poll(now,call.argument<Int>("after") ?: 0)?.toMutableMap()'
b='session?.poll(now,call.argument<Int>("after") ?: 0, call.argument<Boolean>("fast") == true, call.argument<Boolean>("refresh") == true)?.toMutableMap()'
assert s.count(a)==1
p.write_text(s.replace(a,b))
print("PF329_TYPED_PREVIEW_POLL_WIRED")
