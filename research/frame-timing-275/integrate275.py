from pathlib import Path
from shutil import copyfile

here = Path(__file__).parent
root = Path("android/app/src/main/kotlin/com/playforge/playforge")


def once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


stream = (here.parent/'src273/stream273.kt').read_text()
timed = once(stream, 'var decodeNs = 0L', '''val timing = playforge.research.FrameTiming275(32)
        var decodeNs = 0L''')
timed = once(timed, 'decodeNs += System.nanoTime() - start', '''val elapsed = System.nanoTime() - start
            decodeNs += elapsed
            if (!timing.record(accepted, elapsed, verify = verifyPixels@{''')
i = timed.index('            for (pixel')
j = timed.index('            if (!send(accepted,frame))', i)
verify = once(timed[i:j], 'return', 'return@verifyPixels false')
timed = timed[:i] + ''.join('    '+line for line in verify.splitlines(True)) + timed[j:]
timed = once(timed, 'if (!send(accepted,frame)) { error = "no live ACK at frame $accepted"; return }', '''    true
            }, publish = { send(accepted, frame) })) {
                if (error.isEmpty()) error = "no live ACK at frame $accepted"
                return
            }''')
(here/'stream273.kt').write_text(timed)
check = (here.parent/'src273/check273.sh').read_text()
check = once(check, 'check(stream.accepted == count)', '''check(stream.accepted == count)
        check(stream.timing.snapshot().size == count)
        check(stream.timing.complete == (count == 32))
        check(stream.timing.snapshot().sumOf { it.decodeNs } <= stream.decodeNs)''')
(here/'check275.sh').write_text(once(check, 'kotlinc "', 'kotlinc FrameTiming275.kt "'))
if __name__ == '__main__' and root.exists():
    path = root/'WineVirgl274.kt'
    src = once(path.read_text(), stream, timed)
    src = once(src, 'live273.accepted == 32', 'live273.accepted == 32 && live273.timing.complete')
    src = once(src, 'append("Live decode', r'''append("FrameTiming275 ${live273.timing.summary()}\n")
                append("Live decode''')
    copyfile(here/'FrameTiming275.kt', root/'FrameTiming275.kt')
    path.write_text(src)
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    ui = screen.read_text().replace('VirGL RGBA test 274','VirGL RGBA timing 275')
    screen.write_text(ui.replace('اختبار RGBA عبر VirGL 274','قياس توقيت RGBA عبر VirGL 275'))
