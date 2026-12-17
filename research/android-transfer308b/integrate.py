#!/usr/bin/env python3
"""Explicit integration step, run only after independently pinning PF308A artifact."""
import json
import re
import sys
from pathlib import Path

m=json.loads(Path(sys.argv[1]).read_text())
assert m["host"]=="aarch64 Linux" and m["qemu"]=="11.1.4" and m["wine"]=="11.0"
assert m["scope"]=="fixed_synthetic_diagnostic_only" and m["androidExecutionVerified"] is False and m["userGameExecutionAuthorized"] is False
assert (m["cpu"],m["ramMiB"],m["resolution"])==(8,3072,"1280x720")
def pin(name):
    p=m["entries"][name]
    assert type(p["bytes"]) is int and 0<p["bytes"]<=16*1024*1024
    assert re.fullmatch("[0-9a-f]{64}",p["sha256"])
    return f'FixedTransfer308.Pin({p["bytes"]}L, "{p["sha256"]}")'
boot=pin("boot.cpio.gz")
disk=pin("game.raw")
base=Path("android/app/src/main/kotlin/com/playforge/playforge")
activity=base/"MainActivity.kt"
library=base/"GameLibrary301.kt"
def replace(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(p,a)
    p.write_text(s.replace(a,b))
replace(activity,"GameLibrary301(this)", "GameLibrary301(this, ::testFixedTransfer308)")
anchor="    private fun raw170Source(): File {"
addition=f'''
    private fun testFixedTransfer308(): Map<String, Any> {{
        check(wineCandidateBusy.compareAndSet(false, true)) {{ "Engine operation already running" }}
        try {{
            val source = raw170Source()
            val root = File(filesDir.canonicalFile, "linux-guest-review/verified-inert-linux-v1")
            val runner = FixedTransfer308(this, source, root, {boot}, {disk},
                verifyReviewedInputs = {{
                    verifyRaw170Source(source)
                    check(verifyLinuxGuestStage(root) == 15731354L) {{ "Linux guest verification failed" }}
                }},
                foreground = {{ synchronized(linuxBootLock) {{ linuxBootForeground }} }},
                start = {{ builder -> synchronized(linuxBootLock) {{
                    check(linuxBootForeground && linuxBootProcess == null) {{ "Engine not available" }}
                    builder.start().also {{ linuxBootProcess = it }}
                }} }},
                release = {{ process -> synchronized(linuxBootLock) {{
                    if (linuxBootProcess === process) linuxBootProcess = null
                    Unit
                }} }})
            return runner.run()
        }} finally {{
            wineCandidateBusy.set(false)
        }}
    }}
'''
replace(activity,anchor,addition+"\n"+anchor)
replace(library,"internal class GameLibrary301(private val activity: Activity) {",
        "internal class GameLibrary301(private val activity: Activity, private val testFixedTransfer308: () -> Map<String, Any>) {")
replace(library,'                "buildGuestDisk" -> {',
        '''                "testFixedTransfer308" -> {
                    check(call.arguments == null) { "Fixed test does not accept arguments" }
                    work(result) { testFixedTransfer308() }
                }
                "buildGuestDisk" -> {''')
