#!/usr/bin/env python3
"""Exact PF394-to-PF395 opt-in source patch, no runtime assets changed."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1])
retained=len(sys.argv)==3 and sys.argv[2]=="--retained-flutter"
assert len(sys.argv)==2 or retained
def replace(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def edit(name,expected,fn):
    path=root/name;s=path.read_text()
    assert hashlib.sha256(s.encode()).hexdigest()==expected,name
    path.write_text(fn(s))
def library(s):
    s=replace(s,'                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.check(normal.id)',
'''                        val desktopGame=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Run selected game + Zink Desktop Adreno (PF394, experimental offline)"
                        }
                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.addView(desktopGame);choices.check(normal.id)''')
    s=replace(s,'Original game launch verifies the selected folder in place. All graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD. Offline disposable Wine session, 4 GiB guest RAM. No source writes, validated game compatibility, network or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software.',
        'Both selected-game options verify the selected folder in place. All graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD. Offline reviewed direct profile: 8 vCPU, 4 GiB guest RAM, 1280x720 guest desktop. Saved per-game CPU/RAM/resolution settings are not applied to this direct path. Steam/Rockstar authentication and online play are not supported by this offline path. No source writes, validated game compatibility or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software.')
    s=replace(s,'DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop))','DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop,desktopGame))')
    s=replace(s,'val graphicsOnly=choices.checkedRadioButtonId!=normal.id','val graphicsOnly=choices.checkedRadioButtonId!=normal.id && choices.checkedRadioButtonId!=desktopGame.id')
    s=replace(s,'val desktopOnly=choices.checkedRadioButtonId==desktop.id','val desktopOnly=choices.checkedRadioButtonId==desktop.id || choices.checkedRadioButtonId==desktopGame.id')
    s=replace(s,'runDirectGame355(grant,docs,entry,false,false,false)','runDirectGame355(grant,docs,entry,false,false,desktopOnly)')
    s=replace(s,'val synthetic=if(graphicsOnly)try{SyntheticSession390.begin(activity)}catch(e:Exception){busy=false;result.error("LIBRARY_ERROR",e.message?:"Synthetic session unavailable",null);return@setPositiveButton} else null',
'''val synthetic=if(graphicsOnly)try{SyntheticSession390.begin(activity)}catch(e:Exception){busy=false;result.error("LIBRARY_ERROR",e.message?:"Synthetic session unavailable",null);return@setPositiveButton} else null
                                val selected395=if(!graphicsOnly&&desktopOnly)try{SelectedDesktopSession395.begin(activity)}catch(e:Exception){busy=false;result.error("LIBRARY_ERROR",e.message?:"Desktop session unavailable",null);return@setPositiveButton} else null''')
    s=replace(s,'                                    val grant=Uri.parse(row.getString("grant"))\n                                    check(checkGrant(grant))',
'''                                    try {
                                    selected395?.let { it.phase(SelectedDesktopSession395.Phase.MODULE);DesktopModule393.verify(activity){it.check()};it.phase(SelectedDesktopSession395.Phase.SCAN) }
                                    val grant=Uri.parse(row.getString("grant"))
                                    check(checkGrant(grant))''')
    s=replace(s,'val candidates=stageCandidates(grant)\n                                    check(candidates.count{it.uri==selected&&it.path==entry}==1)',
        'val candidates=if(selected395!=null)stageCandidates(grant,selected395.signal){selected395.check()} else stageCandidates(grant)\n                                    check(candidates.count{it.uri==selected&&it.path==entry}==1)')
    s=replace(s,'val docs=candidates.map{c->\n                                        val path=GameStage306.relative(c.path)',
        'val docs=candidates.map{c->\n                                        selected395?.check()\n                                        val path=GameStage306.relative(c.path)')
    s=replace(s,'val bytes=resolver.query(c.uri,arrayOf(android.provider.OpenableColumns.SIZE),null,null,null)?.use { cursor ->',
        'val bytes=(if(selected395==null)resolver.query(c.uri,arrayOf(android.provider.OpenableColumns.SIZE),null,null,null) else resolver.query(c.uri,arrayOf(android.provider.OpenableColumns.SIZE),null,null,null,selected395.signal))?.use { cursor ->')
    s=replace(s,'                                    runDirectGame355(grant,docs,entry,false,false,desktopOnly)\n                                    }',
'''                                    val outcome=runDirectGame355(grant,docs,entry,false,false,desktopOnly)
                                    selected395?.phase(if(outcome["status"]=="library_session_complete")SelectedDesktopSession395.Phase.COMPLETE else SelectedDesktopSession395.Phase.FAILED)
                                    selected395?.report(outcome)?:outcome
                                    }catch(e:Exception){
                                        if(selected395==null)throw e
                                        selected395.phase(SelectedDesktopSession395.Phase.FAILED)
                                        selected395.failure(e)
                                    }finally{if(selected395!=null)SelectedDesktopSession395.end(selected395)}
                                    }''')
    start=s.index("    private fun stageCandidates(")
    end=s.index("    private fun inspect(",start)
    part=s[start:end]
    part=replace(part,'private fun stageCandidates(tree: Uri): List<Candidate> {','private fun stageCandidates(tree: Uri,signal:android.os.CancellationSignal?=null,checkStop:()->Unit={}): List<Candidate> {')
    part=replace(part,'while (queue.isNotEmpty()) {\n            val (id, prefix, depth) = queue.removeFirst()','while (queue.isNotEmpty()) {\n            checkStop()\n            val (id, prefix, depth) = queue.removeFirst()')
    part=replace(part,'val cursor = resolver.query(children, columns, null, null, null) ?: error("Cannot read game folder")','val cursor = (if(signal==null)resolver.query(children, columns, null, null, null) else resolver.query(children, columns, null, null, null,signal)) ?: error("Cannot read game folder")')
    part=replace(part,'while (it.moveToNext()) {\n                    check(++count <= MAX_FILES)','while (it.moveToNext()) {\n                    checkStop()\n                    check(++count <= MAX_FILES)')
    s=s[:start]+part+s[end:]
    return s
def main(s):
    s=replace(s,'check(!(zink389 && desktop393) && (!(zink389||desktop393)||synthetic390!=null)) {"Unreviewed Zink profile"}',
        'DesktopGameRoute395.requireSelection(graphicsDiagnostic360,zink389,desktop393,grant.scheme=="content" && documents.isNotEmpty())\n            check(!desktop393||graphicsDiagnostic360||selected395!=null) {"Selected desktop preflight unavailable"}')
    s=replace(s,'val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.active() else null',
        'val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.active() else null\n        val selected395=if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.active() else null')
    s=replace(s,'            val source=raw338Source()\n            check(source.exists()) { "Import the reviewed reconstructed Wine root first" }',
        '            selected395?.phase(SelectedDesktopSession395.Phase.ROOT)\n            val source=raw338Source()\n            check(source.exists()) { "Import the reviewed reconstructed Wine root first" }')
    s=replace(s,'val scanDeadline=synthetic390?.capDeadline(SyntheticSession390.PREP_MS) ?: (android.os.SystemClock.elapsedRealtime()+3600000L)',
        'val scanDeadline=synthetic390?.capDeadline(SyntheticSession390.PREP_MS) ?: selected395?.capDeadline(3600000L) ?: (android.os.SystemClock.elapsedRealtime()+3600000L)')
    s=replace(s,'synthetic390?.check()\n                check(android.os.SystemClock.elapsedRealtime()<scanDeadline)',
        'synthetic390?.check();selected395?.check()\n                check(android.os.SystemClock.elapsedRealtime()<scanDeadline)')
    s=replace(s,'if(synthetic390!=null)verifySyntheticRaw338Source390(source,guard) else verifyRaw338Source(source)',
        'if(synthetic390!=null||selected395!=null)verifySyntheticRaw338Source390(source,guard) else verifyRaw338Source(source)')
    s=replace(s,'synthetic390?.phase(SyntheticSession390.Phase.CONTROL)','synthetic390?.phase(SyntheticSession390.Phase.CONTROL)\n            selected395?.phase(SelectedDesktopSession395.Phase.CONTROL)')
    s=replace(s,'if(synthetic390!=null)verifySyntheticRaw338Source390(source){synthetic390.check()} else verifyRaw338Source(source)',
        'if(synthetic390!=null||selected395!=null)verifySyntheticRaw338Source390(source){synthetic390?.check();selected395?.check()} else verifyRaw338Source(source)')
    s=replace(s,'&& synthetic390?.live?.stopRequested!=true}','&& synthetic390?.live?.stopRequested!=true && selected395?.live?.stopRequested!=true}')
    s=replace(s,'synthetic390?.phase(SyntheticSession390.Phase.CLEANUP)','synthetic390?.phase(SyntheticSession390.Phase.CLEANUP)\n                selected395?.phase(SelectedDesktopSession395.Phase.CLEANUP)')
    s=replace(s,'override fun onStop() {\n        liveFrameSession?.cancelled = true','override fun onStop() {\n        SelectedDesktopSession395.stopActiveOnBackground()\n        liveFrameSession?.cancelled = true')
    # Existing synthetic boundary and source pinning remain exact; desktop actual
    # still uses ordinary SAF/fingerprints/DirectControl and resource guards.
    return s
def fixed(s):
    s=replace(s,'check(!(zink389 && desktop393) && (!(zink389||desktop393) || graphicsDiagnostic360)) { "Zink backend is synthetic diagnostics only" }',
        'if(zink389||desktop393)DesktopGameRoute395.requireSelection(graphicsDiagnostic360,zink389,desktop393,direct355!=null&&!graphicsDiagnostic360)')
    s=replace(s,'if(graphicsDiagnostic360)SyntheticSession390.require().check()','if(graphicsDiagnostic360)SyntheticSession390.require().check()\n        if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require().check()')
    s=replace(s,'val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.require() else null',
        'val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.require() else null\n            val selected395=if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require() else null')
    for label in ("MODULE","STAGE","BOOT","VERIFY"):
        needle="synthetic390?.phase(SyntheticSession390.Phase."+label+")"
        s=replace(s,needle,needle+"\n            selected395?.phase(SelectedDesktopSession395.Phase."+label+")")
    s=replace(s,'if(desktopModule!=null)DesktopModule393.requireCurrent(activity,desktopModule)\n            val process = start(builder)','if(desktopModule!=null)DesktopModule393.requireCurrent(activity,desktopModule)\n            selected395?.check()\n            val process = start(builder)')
    s=replace(s,'val directDeadline355 = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: (SystemClock.elapsedRealtime() + 3600000L)',
        'val directDeadline355 = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: selected395?.capDeadline(3600000L) ?: (SystemClock.elapsedRealtime() + 3600000L)')
    s=replace(s,'val bootDeadline = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: (SystemClock.elapsedRealtime() + (if (imported == null) 1800000L else 3600000L))',
        'val bootDeadline = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: selected395?.capDeadline(3600000L) ?: (SystemClock.elapsedRealtime() + (if (imported == null) 1800000L else 3600000L))')
    s=replace(s,'else if(synthetic390!=null)synthetic390.live else LibraryLive328.attach()',
        'else if(synthetic390!=null)synthetic390.live else if(selected395!=null)selected395.live else LibraryLive328.attach()')
    s=replace(s,'check(GraphicsInventory360.report(serial).startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE "))',
        'check(GraphicsInventory360.report(serial,desktop393).startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE "))')
    s=replace(s,'if(desktop393)DesktopRoute393.requireRoute(serial) else LibraryVirgl353.requireRoute(routeSerial391)',
'''if(desktop393){
                    if(graphicsDiagnostic360)DesktopRoute393.requireRoute(serial)
                    else {
                        DesktopGameRoute395.requireRoute(raw,serial)
                        phases.add("PF395_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION")
                    }
                } else LibraryVirgl353.requireRoute(routeSerial391)''')
    s=replace(s,'GraphicsInventory360.report(rawLog) + "\\n\\n" + originalLog360 else originalLog360',
        'GraphicsInventory360.report(rawLog,desktop393) + "\\n\\n" + originalLog360 else if(desktop393)DesktopCallbackEvidence394.report(rawLog)+"\\n\\n"+originalLog360 else originalLog360')
    return s
edit("GameLibrary301.kt","8c15e0ab03c4cbbf020c49ed71de03d8143e4568aff97939373942e5a5e94eed",library)
# PF395 social bridge is applied first; exact post-UI MainActivity pin.
edit("MainActivity.kt","969ebe7751a2086ccff09d8d95ae01aceeac5204703b1a63505bce0653a01589" if retained else "fa89953a0de81eb1c6d36e5bd07d0e697c6d490c554ba1275d3fed34ac6dfde7",main)
edit("FixedSession315.kt","0b6254f7ed1db71b55f1998176d3c0f3bd891f052b5d024415909feb733586cc",fixed)
edit("DesktopRoute393.kt","4b73491d584fce58463f2ea8cd4d001b6b4e24ef15d7ff2758bbcaa2b7076996",
     lambda s:replace(s,"GraphicsInventory360.report(serial)","GraphicsInventory360.report(serial,true)"))
edit("DirectChoiceStyle394.kt","e99dad9a0dbc101e151642fca5cee2bdd555f8fabc1459adf55d1329807ce5c1",
     lambda s:replace(s,"check(buttons.size==4 && buttons.all{it.parent===group})","check(buttons.size in 4..5 && buttons.all{it.parent===group} && buttons.map{it.id}.distinct().size==buttons.size)"))
print("PF395_EXPLICIT_DESKTOP_SELECTED_GAME_AND_REPORT_SOURCE_ONLY")
