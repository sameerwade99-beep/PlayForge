"""Add PF355 direct mode only to the exact reviewed PF353 session sources.
This patch is not enabled by an APK build until its guest and app integration gates pass.
"""
import pathlib,sys

def once(s,a,b):
    if s.count(a)!=1: raise ValueError("ambiguous or missing reviewed anchor: "+a[:180])
    return s.replace(a,b)

def fixed(s):
    s=once(s,"    private val fixture353: Boolean = false\n","    private val fixture353: Boolean = false,\n    private val direct355: AndroidDirectBridge355? = null\n")
    s=once(s,"    private val ram = 3072","    private val ram = if (direct355 != null) DirectConfig355.RAM else 3072")
    s=once(s,"    private val trustedPin = if (accelerated353)","    private val trustedPin = if (direct355 != null) FixedProfile309.Pin(36994324L, \"d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586\") else if (accelerated353)")
    s=once(s,'        check(!info.lowMemory && info.availMem >= min) { "Insufficient host memory: ${info.availMem / 1048576L} MiB" }',
        '        if (direct355 != null && min >= DirectConfig355.HOST_AVAILABLE) DirectConfig355.requireMemory(info.availMem,info.totalMem,info.lowMemory,foreground())\n        check(!info.lowMemory && info.availMem >= min) { "Insufficient host memory: ${info.availMem / 1048576L} MiB" }')
    s=once(s,"        var reader: Thread? = null","        var reader: Thread? = null\n        var directReader355: Thread? = null\n        val directError355 = AtomicBoolean(false)\n        val directDone355 = AtomicBoolean(false)")
    s=once(s,'            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)',
        '''            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)
            if (direct355 != null) {
                check(imported != null && worker4 && useNewRoot338 && accelerated353 && !fixture353)
                check(imported.second.entry == DirectControl355.CONTROL_ENTRY)
                check(dataPin.bytes > DirectControl355.PADDING && dataPin.bytes <= 84L*1024*1024)
            }''')
    s=once(s,'                (cpu == 8 && ram == 3072 && scratchPin.bytes == 3221225472L)) { "Unreviewed profile" }\n            resources(5368709120L)',
        '''                (cpu == 8 && ram == 3072 && scratchPin.bytes == 3221225472L) ||
                (direct355 != null && cpu == DirectConfig355.CPU && ram == DirectConfig355.RAM && scratchPin.bytes == DirectConfig355.SCRATCH)) { "Unreviewed profile" }
            val bootMemory355 = if (direct355 != null) DirectConfig355.HOST_AVAILABLE else 5368709120L
            resources(bootMemory355)''')
    s=once(s,'stageAsset(if (accelerated353) "library353/trusted.bin"','stageAsset(if (direct355 != null) "library355/trusted-direct.bin" else if (accelerated353) "library353/trusted.bin"')
    s=once(s,'            val actual = staged.config.readBytes()',
        '''            val actual = if (direct355 == null) staged.config.readBytes() else {
                val sums = File(preparedDir,"expected.sha256")
                check(sums.isFile && sums.canonicalFile == sums.absoluteFile && sums.length() in 1L..(17L*1024*1024))
                verifyFile(sums,FixedProfile309.Pin(sums.length(),checkNotNull(imported).second.checksumsSha256),deadline)
                DirectConfig355.write(dataPin.bytes,dataPin.sha256,sums.readText(Charsets.UTF_8))
            }''')
    s=once(s,'            checkDeadline(deadline, 5368709120L)','            checkDeadline(deadline, bootMemory355)')
    s=once(s,'            val process = start(builder)\n            child = process',
        '''            if (direct355 != null) {
                builder.command(builder.command().toList()+direct355.qemuArgs())
                DirectChild355.wrap(builder)
            }
            val process = start(builder)
            child = process
            if (direct355 != null) {
                val directDeadline355 = SystemClock.elapsedRealtime() + 3600000L
                val pid = DirectChild355.readPid(process) { checkDeadline(directDeadline355) }
                directReader355 = Thread {
                    try {
                        direct355.serve(pid,8_000_000) { checkDeadline(directDeadline355) }
                        directDone355.set(true)
                    } catch (_: Exception) {
                        directError355.set(true)
                        process.destroyForcibly()
                    }
                }.apply { isDaemon = true; start() }
                phases.add("PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED")
            }''')
    s=once(s,'                check(!failedRead.get())','                check(!failedRead.get() && !directError355.get())')
    s=once(s,'            reader.join(5000)\n            check(!reader.isAlive && !failedRead.get()) { "Guest output incomplete" }',
        '''            reader.join(5000)
            check(!reader.isAlive && !failedRead.get()) { "Guest output incomplete" }
            if (direct355 != null) {
                directReader355?.join(5000)
                check(directReader355?.isAlive == false && directDone355.get() && !directError355.get()) { "Direct source transport incomplete" }
            }''')
    s=once(s,'            guestExit = FixedSessionEvidence315.requireSuccess(serial, if (imported == null) session.expectedExit else null, dataPin.bytes)',
        '''            guestExit = FixedSessionEvidence315.requireSuccess(serial, if (imported == null) session.expectedExit else null, dataPin.bytes)
            if (direct355 != null) {
                DirectSessionEvidence355.requireSuccess(serial)
                phases.add("PF355_ANDROID_METADATA_CONTROL_AND_DIRECT_SOURCE_OK")
            }''')
    s=once(s,'            reader?.join(1000)\n            LibraryLive328.detach(live)',
        '''            if (direct355 != null) {
                runCatching { direct355.close() }
                directReader355?.join(1000)
            }
            reader?.join(1000)
            LibraryLive328.detach(live)''')
    return s

def main():
    root=pathlib.Path(sys.argv[1])
    p=root/"FixedSession315.kt"
    s=p.read_text();new=fixed(s)
    assert new.count("direct355")>=12
    p.write_text(new)
    print("PF355_EXACT_SESSION_ADDITIVE_PATCH_OK")

if __name__=="__main__":main()
