#!/usr/bin/env python3
"""Exact PF394-to-PF395 opt-in source patch, no runtime assets changed."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1])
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
        'Both selected-game options verify the selected folder in place. All graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD. Offline disposable Wine session, 4 GiB guest RAM. Steam/Rockstar authentication and online play are not supported by this offline path. No source writes, validated game compatibility or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software.')
    s=replace(s,'DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop))','DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop,desktopGame))')
    s=replace(s,'val graphicsOnly=choices.checkedRadioButtonId!=normal.id','val graphicsOnly=choices.checkedRadioButtonId!=normal.id && choices.checkedRadioButtonId!=desktopGame.id')
    s=replace(s,'val desktopOnly=choices.checkedRadioButtonId==desktop.id','val desktopOnly=choices.checkedRadioButtonId==desktop.id || choices.checkedRadioButtonId==desktopGame.id')
    s=replace(s,'runDirectGame355(grant,docs,entry,false,false,false)','runDirectGame355(grant,docs,entry,false,false,desktopOnly)')
    return s
def main(s):
    s=replace(s,'check(!(zink389 && desktop393) && (!(zink389||desktop393)||synthetic390!=null)) {"Unreviewed Zink profile"}',
        'DesktopGameRoute395.requireSelection(graphicsDiagnostic360,zink389,desktop393,grant.scheme=="content" && documents.isNotEmpty())')
    # Existing synthetic boundary and source pinning remain exact; desktop actual
    # still uses ordinary SAF/fingerprints/DirectControl and resource guards.
    return s
def fixed(s):
    s=replace(s,'check(!(zink389 && desktop393) && (!(zink389||desktop393) || graphicsDiagnostic360)) { "Zink backend is synthetic diagnostics only" }',
        'if(zink389||desktop393)DesktopGameRoute395.requireSelection(graphicsDiagnostic360,zink389,desktop393,direct355!=null&&!graphicsDiagnostic360)')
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
# PF395 social bridge patches MainActivity after this one; explicit source pin before either.
edit("MainActivity.kt","969ebe7751a2086ccff09d8d95ae01aceeac5204703b1a63505bce0653a01589",main)
edit("FixedSession315.kt","0b6254f7ed1db71b55f1998176d3c0f3bd891f052b5d024415909feb733586cc",fixed)
edit("DesktopRoute393.kt","4b73491d584fce58463f2ea8cd4d001b6b4e24ef15d7ff2758bbcaa2b7076996",
     lambda s:replace(s,"GraphicsInventory360.report(serial)","GraphicsInventory360.report(serial,true)"))
edit("DirectChoiceStyle394.kt","e99dad9a0dbc101e151642fca5cee2bdd555f8fabc1459adf55d1329807ce5c1",
     lambda s:replace(s,"check(buttons.size==4 && buttons.all{it.parent===group})","check(buttons.size in 4..5 && buttons.all{it.parent===group} && buttons.map{it.id}.distinct().size==buttons.size)"))
print("PF395_EXPLICIT_DESKTOP_SELECTED_GAME_AND_REPORT_SOURCE_ONLY")
