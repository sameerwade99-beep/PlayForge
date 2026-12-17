#!/usr/bin/env python3
"""Integrate fixed 309B profile inputs only after pinned host proof."""
import hashlib,json,re,sys
from pathlib import Path
m=json.loads(Path(sys.argv[1]).read_text())
assert m["scope"]=="fixed_synthetic_diagnostics_only" and m["host"]=="aarch64 Linux" and m["qemu"]=="11.1.4" and m["wine"]=="11.0"
assert m["androidVerified"] is False and m["userGameExecutionAuthorized"] is False
assert set(m["profiles"])=={"4","8"}
def pin(p):
    assert type(p["bytes"]) is int and p["bytes"]>0 and re.fullmatch("[0-9a-f]{64}",p["sha256"])
    return f'FixedProfile309.Pin({p["bytes"]}L, "{p["sha256"]}")'
branches=[]
for cpu,ram,res,scratch in ((4,2048,"960x540",536870912),(8,3072,"1280x720",3221225472)):
    p=m["profiles"][str(cpu)]
    assert (p["cpu"],p["ramMiB"],p["resolution"],p["scratchBytes"])==(cpu,ram,res,scratch)
    h=hashlib.sha256()
    for _ in range(scratch//1048576):
        h.update(bytes(1048576))
    sp=pin({"bytes":scratch,"sha256":h.hexdigest()})
    b,d=(pin(p["entries"][n]) for n in ("boot.cpio.gz","game.raw"))
    branches.append(f'{cpu} -> FixedProfile309(this, source, root, {cpu}, {ram}, {sp}, {b}, {d}, verify, foreground, start, release)')
base=Path("android/app/src/main/kotlin/com/playforge/playforge")
activity=base/"MainActivity.kt"
library=base/"GameLibrary301.kt"
def replace(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(p,a)
    p.write_text(s.replace(a,b))
replace(activity,"GameLibrary301(this, ::testFixedTransfer308)", "GameLibrary301(this, ::testFixedTransfer308, ::testFixedProfile309)")
anchor="    private fun raw170Source(): File {"
branch_code="\n                ".join(branches)
addition=f'''
    private fun testFixedProfile309(cpu: Int): Map<String, Any> {{
        check(cpu == 4 || cpu == 8) {{ "Unreviewed fixed profile" }}
        check(wineCandidateBusy.compareAndSet(false, true)) {{ "Engine operation already running" }}
        try {{
            val source = raw170Source()
            val root = File(filesDir.canonicalFile, "linux-guest-review/verified-inert-linux-v1")
            val verify: () -> Unit = {{
                verifyRaw170Source(source)
                check(verifyLinuxGuestStage(root) == 15731354L) {{ "Linux guest verification failed" }}
            }}
            val foreground: () -> Boolean = {{ synchronized(linuxBootLock) {{ linuxBootForeground }} }}
            val start: (ProcessBuilder) -> Process = {{ builder -> synchronized(linuxBootLock) {{
                check(linuxBootForeground && linuxBootProcess == null) {{ "Engine not available" }}
                builder.start().also {{ linuxBootProcess = it }}
            }} }}
            val release: (Process) -> Unit = {{ process -> synchronized(linuxBootLock) {{
                if (linuxBootProcess === process) linuxBootProcess = null
                Unit
            }} }}
            val runner = when (cpu) {{
                {branch_code}
                else -> error("Unreviewed profile")
            }}
            return runner.run()
        }} finally {{
            wineCandidateBusy.set(false)
        }}
    }}
'''
replace(activity,anchor,addition+"\n"+anchor)
replace(library,"private val testFixedTransfer308: () -> Map<String, Any>) {",
        "private val testFixedTransfer308: () -> Map<String, Any>, private val testFixedProfile309: (Int) -> Map<String, Any>) {")
replace(library,'                "buildGuestDisk" -> {',
        '''                "testFixedProfile309" -> {
                    val cpu = call.arguments as? Int ?: error("Fixed profile must be integer")
                    check(cpu == 4 || cpu == 8) { "Unreviewed fixed profile" }
                    work(result) { testFixedProfile309(cpu) }
                }
                "buildGuestDisk" -> {''')
