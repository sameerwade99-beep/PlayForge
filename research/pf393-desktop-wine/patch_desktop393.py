"""PF393 opt-in desktop synthetic backend layered on exact reviewed PF391 parser.
No game launch change; no native/Flutter/guest asset modification."""
import hashlib,pathlib,sys,xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1]);manifest=pathlib.Path(sys.argv[2])
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def edit(n,f,sha=None):
    p=root/n;raw=p.read_bytes()
    if sha:assert hashlib.sha256(raw).hexdigest()==sha,n
    s=raw.decode();v=f(s);assert v!=s;p.write_text(v)
def library(s):
    s=once(s,"String, Boolean, Boolean) -> Map<String, Any>","String, Boolean, Boolean, Boolean) -> Map<String, Any>")
    s=once(s,"                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.check(normal.id)",'''                        val desktop=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Graphics inventory + Zink Desktop Adreno (PF392 required, no game scan)"
                        }
                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.check(normal.id)''')
    s=once(s,"Both graphics inventory options","All graphics inventory options")
    s=once(s,"val zinkOnly=choices.checkedRadioButtonId==zink.id","val zinkOnly=choices.checkedRadioButtonId==zink.id\n                                val desktopOnly=choices.checkedRadioButtonId==desktop.id")
    s=once(s,"SyntheticFixture390.ENTRY,true,zinkOnly)","SyntheticFixture390.ENTRY,true,zinkOnly,desktopOnly)")
    return once(s,"runDirectGame355(grant,docs,entry,false,false)","runDirectGame355(grant,docs,entry,false,false,false)")
def activity(s):
    s=once(s,"graphicsDiagnostic360: Boolean, zink389: Boolean): Map<String, Any>","graphicsDiagnostic360: Boolean, zink389: Boolean, desktop393:Boolean): Map<String, Any>")
    s=once(s,'check(!zink389||synthetic390!=null) {"Unreviewed Zink profile"}','check(!(zink389 && desktop393) && (!(zink389||desktop393)||synthetic390!=null)) {"Unreviewed Zink profile"}')
    return once(s,"bridge,graphicsDiagnostic360,zink389).run()","bridge,graphicsDiagnostic360,zink389,desktop393).run()")
def fixed(s):
    s=once(s,"    private val zink389: Boolean = false","    private val zink389: Boolean = false,\n    private val desktop393:Boolean=false")
    s=once(s,'check(!zink389 || graphicsDiagnostic360) { "Zink backend is synthetic diagnostics only" }','check(!(zink389 && desktop393) && (!(zink389||desktop393) || graphicsDiagnostic360)) { "Zink backend is synthetic diagnostics only" }')
    s=once(s,"if(zink389)synthetic390?.phase(SyntheticSession390.Phase.MODULE)","if(zink389||desktop393)synthetic390?.phase(SyntheticSession390.Phase.MODULE)")
    s=once(s,'            if (zinkModule != null) phases.add("PF389_ANDROID_INSTALLED_MODULE_CERT_VERSION_HASH_OK")','''            if (zinkModule != null) phases.add("PF389_ANDROID_INSTALLED_MODULE_CERT_VERSION_HASH_OK")
            val desktopModule=if(desktop393)DesktopModule393.verify(activity){checkDeadline(deadline,bootMemory355)} else null
            if(desktopModule!=null)phases.add("PF393_ANDROID_EXACT_PF392_APK_CERT_VERSION_NATIVE_HASH_OK")''')
    s=once(s,"            val builder = ProcessBuilder(engine.absolutePath,",'''            val selectedEngine=if(desktopModule!=null)File(desktopModule.directory,DesktopModule393.engineName) else engine
            val displayArgs=LibraryVirgl353.displayArgs(accelerated353).let{if(desktop393)DesktopRoute393.displayArgs(it) else it}
            val builder = ProcessBuilder(selectedEngine.absolutePath,''')
    s=once(s,"*LibraryVirgl353.displayArgs(accelerated353).toTypedArray()","*displayArgs.toTypedArray()")
    s=once(s,'            if (graphicsDiagnostic360) env["PLAYFORGE_PF348_TRACE"] = "1"','''            if(desktopModule!=null){
                DesktopModule393.requireCurrent(activity,desktopModule)
                DesktopModule393.configure(env,desktopModule)
                phases.add("PF393_ANDROID_PRIVATE_ZINK_DESKTOP_NORP_SELECTED")
            }
            if (graphicsDiagnostic360) env["PLAYFORGE_PF348_TRACE"] = "1"''')
    s=once(s,"            val process = start(builder)","            if(desktopModule!=null)DesktopModule393.requireCurrent(activity,desktopModule)\n            val process = start(builder)")
    s=once(s,"                    guard335.verify()\n                    nextIdentityCheck335","                    guard335.verify()\n                    if(desktopModule!=null)DesktopModule393.requireCurrent(activity,desktopModule)\n                    nextIdentityCheck335")
    s=once(s,"GraphicsRoute391.scope(serial,zinkModule!=null)","GraphicsRoute391.scope(serial,zinkModule!=null||desktopModule!=null)")
    s=once(s,'                    if (zinkModule != null) {','''                    if(desktopModule!=null){
                        DesktopModule393.requireCurrent(activity,desktopModule)
                        DesktopRoute393.requireRoute(serial)
                        phases.add("PF393_ANDROID_DESKTOP_NATIVE_AND_GUEST_ROUTE_READY")
                        DesktopRoute393.requireMatrix(serial)
                        phases.add("PF393_ANDROID_WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION")
                    }
                    if (zinkModule != null) {''')
    s=once(s,"                LibraryVirgl353.requireRoute(routeSerial391)","                if(desktop393)DesktopRoute393.requireRoute(serial) else LibraryVirgl353.requireRoute(routeSerial391)")
    s=once(s,'        val log = if (graphicsDiagnostic360) GraphicsInventory360.report(rawLog) + "\\n\\n" + originalLog360 else originalLog360','''        val log = if (graphicsDiagnostic360) (if(desktop393)DesktopRoute393.report(rawLog)+"\\n\\n" else "")+GraphicsInventory360.report(rawLog) + "\\n\\n" + originalLog360 else originalLog360''')
    return s
edit("GameLibrary301.kt",library,"80228028d2e001d5ca7436ba8f3996e72c8feac4e82d9cf871c61662e0791ded")
edit("MainActivity.kt",activity,"dc7556532d31573a7ef1d7ce3b3a80e2bd541026921296d393f81973f32f960b")
edit("FixedSession315.kt",fixed)
old=manifest.read_text();tree=ET.fromstring(old);ns="{http://schemas.android.com/apk/res/android}"
new=once(old,'        <package android:name="com.playforge.diagnostics.guest387" />','        <package android:name="com.playforge.diagnostics.guest387" />\n        <package android:name="com.playforge.diagnostics.desktop392" />')
after=ET.fromstring(new);q=after.find("queries");m=[e for e in q if e.tag=="package" and e.attrib.get(ns+"name")=="com.playforge.diagnostics.desktop392"];assert len(m)==1
q.remove(m[0])
def shape(e):return (e.tag,sorted(e.attrib.items()),(e.text or "").strip(),[shape(c) for c in e])
assert shape(tree)==shape(after)
manifest.write_text(new)
print("PF393_ONLY_EXPLICIT_DESKTOP_SYNTHETIC_ROUTE_SOURCE_AND_QUERY_PATCH_OK")
