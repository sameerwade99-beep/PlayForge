#!/usr/bin/env python3
"""Wrap the existing manual performance controls in one vertical scroll view.
Run after the verified 246/247 integration, before source validation and APK build.
No change to profile selections, defaults, engine or safety gates.
"""
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
start='setView(android.widget.LinearLayout(this@MainActivity).apply {'
end='addView(checkNotNull(surfaceOpt238))\n                          })'
assert s.count(start)==1 and s.count(end)==1
a=s.index(start)
b=s.index(end,a)+len(end)
original=s[a:b]
assert 'addView(radio)' in original
assert 'addView(checkNotNull(optInRam242))' in original
for name in ('fullOpt242','fusedOpt243','deltaOpt245','optimizedOpt246','rawOpt234','surfaceOpt238'):
    assert original.count('addView(checkNotNull('+name+'))')==1,name
replacement=original.replace(start,'''setView(android.widget.ScrollView(this@MainActivity).apply {
                              isFillViewport = false
                              isVerticalScrollBarEnabled = true
                              isScrollbarFadingEnabled = false
                              isFocusableInTouchMode = true
                              addView(android.widget.LinearLayout(this@MainActivity).apply {''',1)
replacement=replacement.replace(end,'''addView(checkNotNull(surfaceOpt238))
                              }, android.widget.FrameLayout.LayoutParams(
                                  android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                                  android.view.ViewGroup.LayoutParams.WRAP_CONTENT))
                          })''',1)
# Exact preservation of every existing option, order and state.
assert [x.strip() for x in original.splitlines() if 'addView(checkNotNull(' in x]==[x.strip() for x in replacement.splitlines() if 'addView(checkNotNull(' in x]
s=s[:a]+replacement+s[b:]
p.write_text(s)
print("PLAYFORGE_247_SCROLLABLE_PERFORMANCE_DIALOG_SOURCE_OK")
