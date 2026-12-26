#!/usr/bin/env python3
"""Exact PF395 signed-source overlay: one explicit offline live-screen route.
No old native, Flutter, manifest permissions, trusted guest or existing route changes."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1])
tests=pathlib.Path(sys.argv[2])
size=int(sys.argv[3]);sha=sys.argv[4]
assert len(sys.argv)==5 and 0<size<=1024*1024 and len(sha)==64 and all(c in '0123456789abcdef' for c in sha)
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def source(n,expected):
    p=root/n;s=p.read_text()
    assert hashlib.sha256(s.encode()).hexdigest()==expected,(n,hashlib.sha256(s.encode()).hexdigest())
    return p,s
def edit(n,expected,fn):
    p,s=source(n,expected);p.write_text(fn(s))
def selected(s):
    s=one(s,'class State internal constructor(private val activity:Activity,val live:LibraryLive328) {','class State internal constructor(private val activity:Activity,val live:LibraryLive328,val liveScreen416:Boolean) {')
    s=one(s,'fun begin(activity:Activity):State {','fun begin(activity:Activity,liveScreen416:Boolean=false):State {')
    return one(s,'val s=State(activity,live)','val s=State(activity,live,liveScreen416)')
def lib(s):
    s=one(s,'                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.addView(desktopGame);choices.check(normal.id)',
'''                        val liveScreen=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Live Screen 720p + Zink Desktop Adreno / الشاشة المباشرة (PF394 module, offline)"
                        }
                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.addView(desktopGame);choices.addView(liveScreen);choices.check(normal.id)''')
    s=one(s,'Both selected-game options verify the selected folder in place.','All three selected-game options verify the selected folder in place. Live Screen displays actual 720p guest pixels with bounded single taps and a Stop button; no gameplay FPS, keyboard/controller, sound or online certification.')
    s=one(s,'listOf(normal,original,zink,desktop,desktopGame)','listOf(normal,original,zink,desktop,desktopGame,liveScreen)')
    s=one(s,'val graphicsOnly=choices.checkedRadioButtonId!=normal.id && choices.checkedRadioButtonId!=desktopGame.id',
'''val liveOnly416=choices.checkedRadioButtonId==liveScreen.id
                                val graphicsOnly=choices.checkedRadioButtonId!=normal.id && choices.checkedRadioButtonId!=desktopGame.id && !liveOnly416''')
    s=one(s,'val desktopOnly=choices.checkedRadioButtonId==desktop.id || choices.checkedRadioButtonId==desktopGame.id',
        'val desktopOnly=choices.checkedRadioButtonId==desktop.id || choices.checkedRadioButtonId==desktopGame.id || liveOnly416')
    return one(s,'SelectedDesktopSession395.begin(activity)','SelectedDesktopSession395.begin(activity,liveOnly416)')
def fixed(s):
    s=one(s,'        var directReader355: Thread? = null','''        var directReader355: Thread? = null
        var screen416:LiveScreen416?=null
        var screenReader416:Thread?=null
        val screenError416=AtomicBoolean(false)''')
    s=one(s,'            val selected395=if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require() else null',
'''            val selected395=if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require() else null
            val screenMode416=selected395?.liveScreen416==true
            check(!screenMode416||(direct355!=null&&desktop393&&!graphicsDiagnostic360&&!fixture353))
            val capsulePin416=if(screenMode416)FixedProfile309.Pin(%sL,"%s") else null'''%(size,sha))
    s=one(s,'storage335.usableSpace >= 9663676416L + trustedPin.bytes +','storage335.usableSpace >= 9663676416L + trustedPin.bytes + (capsulePin416?.bytes?:0L) +')
    s=one(s,'            val preparedDir: File',
'''            val capsule416=if(capsulePin416!=null)File(dir,"live416.bin").also{
                stageAsset("library416/live-screen-delta.bin",it,capsulePin416,deadline)
                phases.add("PF416_ANDROID_EXACT_ADDITIVE_GUEST_CAPSULE_OK")
            } else null
            val preparedDir: File''')
    s=one(s,'                trusted.inputStream().use { verify(it, trustedPin, deadline, out) }\n                out.write(actual)',
'''                trusted.inputStream().use { verify(it, trustedPin, deadline, out) }
                if(capsule416!=null)capsule416.inputStream().use { verify(it,checkNotNull(capsulePin416),deadline,out) }
                out.write(actual)''')
    s=one(s,'            val displayArgs=LibraryVirgl353.displayArgs(accelerated353).let{if(desktop393)DesktopRoute393.displayArgs(it) else it}',
'''            val displayArgs=LibraryVirgl353.displayArgs(accelerated353).let{if(desktop393)DesktopRoute393.displayArgs(it) else it}
                .let{if(screenMode416)LiveScreen416.displayArgs(it) else it}''')
    s=one(s,'                builder.command(builder.command().toList()+direct355.qemuArgs())\n                DirectChild355.wrap(builder)',
'''                builder.command(builder.command().toList()+direct355.qemuArgs())
                if(screenMode416){
                    val selected=checkNotNull(selected395)
                    selected.phase(SelectedDesktopSession395.Phase.BOOT)
                    val screen=LiveScreen416.prepare(activity,dir,{selected.stop()}){checkDeadline(deadline)}
                    screen416=screen
                    builder.command(builder.command().toList()+screen.qemuArgs())
                }
                DirectChild355.wrap(builder)''')
    s=one(s,'                phases.add("PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED")',
'''                screen416?.let { screen ->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(_:Exception){screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF416_ANDROID_PRIVATE_LIVE_SCREEN_TRANSPORT_STARTED")
                }
                phases.add("PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED")''')
    s=one(s,'val bridge = if (imported == null) null else','val bridge = if (imported == null || screenMode416) null else')
    s=one(s,'                                check(output.size() + n <= MAX_OUTPUT) { "Guest output budget exceeded" }',
'''                                check(output.size() + n <= (if(screenMode416)4*MAX_OUTPUT else MAX_OUTPUT)) { "Guest output budget exceeded" }
                                screen416?.observe(buf,n)''')
    s=one(s,'                check(!failedRead.get() && !directError355.get())','                check(!failedRead.get() && !directError355.get() && !screenError416.get())')
    s=one(s,'            check(process.exitValue() == 0) { "QEMU exit: ${process.exitValue()}" }',
'''            if(screenMode416){
                screenReader416?.join(10000)
                check(screenReader416?.isAlive==false&&!screenError416.get()){ "Live screen reader incomplete" }
            }
            check(process.exitValue() == 0) { "QEMU exit: ${process.exitValue()}" }''')
    s=one(s,'            val raw = output.toString("UTF-8")',
'''            val raw = output.toString("UTF-8")
            if(screenMode416){
                checkNotNull(screen416).requireClean(raw)
                phases.add("PF416_ANDROID_REAL_720P_SURFACE_AND_GUEST_TERMINAL_VERIFIED_NO_GAME_CERTIFICATION")
            }''')
    s=one(s,'            verifyFile(boot, bootPin, finalDeadline)',
'''            verifyFile(boot, bootPin, finalDeadline)
            if(capsule416!=null)verifyFile(capsule416,checkNotNull(capsulePin416),finalDeadline)''')
    s=one(s,'                        DesktopGameRoute395.requireRoute(raw,serial)\n                        phases.add("PF395_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION")',
'''                        if(screenMode416){
                            DesktopGameRoute416.requireRoute(raw,serial)
                            phases.add("PF416_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION")
                        }else{
                            DesktopGameRoute395.requireRoute(raw,serial)
                            phases.add("PF395_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION")
                        }''')
    s=one(s,'            reader?.join(1000)\n            LibraryLive328.detach(live)',
'''            screen416?.let{
                runCatching{it.close()}
                screenReader416?.join(5000)
                phases.add(it.summary())
                if(screenReader416?.isAlive==true)phases.add("PF416_ANDROID_LIVE_SCREEN_WORKER_CLEANUP_INCOMPLETE")
            }
            reader?.join(1000)
            LibraryLive328.detach(live)''')
    s=one(s,'            if (child?.isAlive != true) workspace?.let {','            if (child?.isAlive != true&&screenReader416?.isAlive!=true) workspace?.let {')
    return s
edit("SelectedDesktopSession395.kt","98a622f784dac6cf53d58d11e1345d04817a283b902f92dd6202767bce42f8ec",selected)
edit("DirectChoiceStyle394.kt","f618fc05a36b660eee7206f02f3e274b27846b86b607bf56d5e2cbf0aebb6970",
     lambda s:one(s,"buttons.size in 4..5","buttons.size in 4..6"))
edit("GameLibrary301.kt","abf8c048e29739dd930ff072a1da6a16db76f1ad1099c13fa517f1654cb63890",lib)
edit("FixedSession315.kt","5649f9cfd47d28dd64d16495fdb33e4f0ddeef316c88efca43e53f818c1a2e99",fixed)
# Old fifth route remains byte-for-byte. The explicit sixth route has the real
# callback order: native initial EGL/derivative before guest Xvfb stop, then
# desktop VirGL init triggered by guest DRM, before the guest GLX readiness.
legacy=(root/"DesktopGameRoute395.kt").read_text()
new=one(legacy,"internal object DesktopGameRoute395","internal object DesktopGameRoute416")
new=one(new,"            lines.indexOf(native.last())<lines.indexOf(guest.first()))",
             """            lines.indexOf(native[5])<lines.indexOf(guest.first()) &&
            lines.indexOf(guest.first())<lines.indexOf(native[6]) &&
            lines.indexOf(native.last())<lines.indexOf(guest[1]))""")
(root/"DesktopGameRoute416.kt").write_text(new)
oldtest=(tests/"DesktopGameRoute395Test.kt").read_text()
test=oldtest.replace("DesktopGameRoute395","DesktopGameRoute416")
test=one(test,'private val good=(native+sync).joinToString("\\n")+"\\n"+callback+"PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT\\n"+gl+stages.joinToString("\\n")+"\\nPF315_GUEST_PROCESS_EXIT=5\\n"',
'''private val good=(native.take(6)+sync).joinToString("\\n")+"\\nPF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT\\n"+
        native[6]+"\\n"+callback+native[7]+"\\n"+gl+stages.joinToString("\\n")+"\\nPF315_GUEST_PROCESS_EXIT=5\\n"''')
test=one(test,'        reject(good+"PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED\\n")',
'''        reject(good+"PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED\\n")
        reject(good.replace(native[6]+"\\n","").replace(native[5]+"\\n",native[5]+"\\n"+native[6]+"\\n"))
        reject(good.replace(native[7]+"\\n","").replace(stages[0]+"\\n",stages[0]+"\\n"+native[7]+"\\n"))''')
(tests/"DesktopGameRoute416Test.kt").write_text(test)
print("PF416_EXACT_EXPLICIT_SIXTH_LIVE_SCREEN_SOURCE_OVERLAY")
