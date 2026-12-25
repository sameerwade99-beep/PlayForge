"""PF389 additive opt-in. Exact PF360 source hashes required. No default route change."""
import hashlib,pathlib,sys,re,xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1]);manifest=pathlib.Path(sys.argv[2])
pins={
"FixedSession315.kt":"20a9dc7d82d264bf45cebcd7b4ac718d514444b6745a398ad1a668a4635e6dc0",
"MainActivity.kt":"3953a68719f137f696b41ebec5907f3495ba16d9dfa0996fb4d99f33ae8e6a9f",
"GameLibrary301.kt":"c5ca28784560c9b470d5acebea9bc1b30b58287108ddcafdacf514d4c45daa79"
}
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def edit(n,f):
    p=root/n;raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[n],n
    s=raw.decode();new=f(s);assert new!=s;p.write_text(new)
def library(s):
    s=once(s,"private val runDirectGame355: (Uri, List<AndroidDirectBridge355.Document>, String, Boolean) -> Map<String, Any>","private val runDirectGame355: (Uri, List<AndroidDirectBridge355.Document>, String, Boolean, Boolean) -> Map<String, Any>")
    a='                "launchDirectGame355" -> {';b='                "launchAcceleratedGame353", "testAccelerated353" -> {'
    assert s.count(a)==s.count(b)==1
    i=s.index(a);j=s.index(b);block=s[i:j]
    block=once(block,'''                        val graphicsChoice=android.widget.CheckBox(activity).apply {
                            text="Graphics inventory only (runs a fixed synthetic diagnostic, NOT the selected game)"
                            isChecked=false
                        }''','''                        val choices=android.widget.RadioGroup(activity).apply { orientation=android.widget.LinearLayout.VERTICAL }
                        val normal=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Run selected game (original backend)"
                        }
                        val original=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Graphics inventory only (original backend, synthetic)"
                        }
                        val zink=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Graphics inventory + Zink Adreno (PF388 module required, synthetic Wine/Direct3D)"
                        }
                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.check(normal.id)''')
    block=once(block,'.setView(graphicsChoice)','.setView(choices)')
    block=once(block,'val graphicsOnly=graphicsChoice.isChecked','val graphicsOnly=choices.checkedRadioButtonId!=normal.id\n                                val zinkOnly=choices.checkedRadioButtonId==zink.id')
    block=once(block,'runDirectGame355(grant,docs,entry,graphicsOnly)','runDirectGame355(grant,docs,entry,graphicsOnly,zinkOnly)')
    return s[:i]+block+s[j:]
def activity(s):
    s=once(s,"private fun runDirectGame355(grant: android.net.Uri, documents: List<AndroidDirectBridge355.Document>, entry: String, graphicsDiagnostic360: Boolean): Map<String, Any>","private fun runDirectGame355(grant: android.net.Uri, documents: List<AndroidDirectBridge355.Document>, entry: String, graphicsDiagnostic360: Boolean, zink389: Boolean): Map<String, Any>")
    s=once(s,"verify,liveForeground,start,release,parent to meta,true,true,true,false,bridge,graphicsDiagnostic360).run()","verify,liveForeground,start,release,parent to meta,true,true,true,false,bridge,graphicsDiagnostic360,zink389).run()")
    return s
def fixed(s):
    s=once(s,"    private val graphicsDiagnostic360: Boolean = false","    private val graphicsDiagnostic360: Boolean = false,\n    private val zink389: Boolean = false")
    s=once(s,'            check(!graphicsDiagnostic360 || (direct355 != null && accelerated353 && !fixture353)) { "Unreviewed graphics diagnostic profile" }','            check(!zink389 || graphicsDiagnostic360) { "Zink backend is synthetic diagnostics only" }\n            check(!graphicsDiagnostic360 || (direct355 != null && accelerated353 && !fixture353)) { "Unreviewed graphics diagnostic profile" }')
    s=once(s,'            verifyFile(source, activeSourcePin, deadline)','''            val zinkModule = if (zink389) ZinkModule389.verify(activity) { checkDeadline(deadline, bootMemory355) } else null
            if (zinkModule != null) phases.add("PF389_ANDROID_INSTALLED_MODULE_CERT_VERSION_HASH_OK")
            verifyFile(source, activeSourcePin, deadline)''')
    s=once(s,'            if (accelerated353) env["LD_LIBRARY_PATH"] = nativeDirectory.absolutePath','''            if (accelerated353) env["LD_LIBRARY_PATH"] = nativeDirectory.absolutePath
            if (zinkModule != null) {
                ZinkModule389.requireCurrent(activity,zinkModule)
                ZinkModule389.configure(env,zinkModule)
                phases.add("PF389_ANDROID_PRIVATE_ZINK_NORP_SELECTED")
            }''')
    s=once(s,'                    phases.add("PF360_ANDROID_SYNTHETIC_GRAPHICS_INVENTORY_OK")','''                    phases.add("PF360_ANDROID_SYNTHETIC_GRAPHICS_INVENTORY_OK")
                    if (zinkModule != null) {
                        ZinkModule389.requireCurrent(activity,zinkModule)
                        check(ZinkModule389.actualHardware(raw,serial)) { "Zink Adreno host/guest/fixed-sync evidence incomplete" }
                        phases.add("PF389_ANDROID_WINE_ZINK_ADRENO_SYNTHETIC_MATRIX_COMPLETE_NO_GAME_CERTIFICATION")
                    }''')
    return s
for n,f in (("GameLibrary301.kt",library),("MainActivity.kt",activity),("FixedSession315.kt",fixed)):edit(n,f)
# Add only package visibility for the reviewed installed signed module.
old=manifest.read_text();tree=ET.fromstring(old);ns="{http://schemas.android.com/apk/res/android}"
q=tree.find("queries");assert not any(e.attrib.get(ns+"name")=="com.playforge.diagnostics.guest387" for e in tree.findall(".//queries/package"))
if q is None:
    new=once(old,"</manifest>",'    <queries><package android:name="com.playforge.diagnostics.guest387" /></queries>\n</manifest>')
else:
    new=once(old,"<queries>",'<queries>\n        <package android:name="com.playforge.diagnostics.guest387" />')
after=ET.fromstring(new);a=after.find("queries");m=[e for e in a if e.tag=="package" and e.attrib.get(ns+"name")=="com.playforge.diagnostics.guest387"];assert len(m)==1
a.remove(m[0])
if q is None:after.remove(a)
def shape(e):return (e.tag,sorted(e.attrib.items()),(e.text or "").strip(),[shape(c) for c in e])
assert shape(tree)==shape(after)
manifest.write_text(new)
print("PF389_EXACT_OPTIN_ONLY_SOURCE_AND_PACKAGE_VISIBILITY_PATCH")
