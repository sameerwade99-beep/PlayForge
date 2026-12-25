"""PF360 research opt-in only. Apply to exact already replayed PF356 generated Kotlin sources."""
import json,pathlib,re,sys
root,manifest=map(pathlib.Path,sys.argv[1:])
meta=json.loads(manifest.read_text())
assert meta["old_sha256"]=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
assert meta["kernel_bootstrap_sha256"]=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
assert meta["scope"]=="research-only synthetic guest, no game or device certification"
assert 35000000<=meta["trusted_bytes"]<=40000000 and re.fullmatch("[0-9a-f]{64}",meta["trusted_sha256"])
assert 1<=meta["synthetic_exe_bytes"]<=1048576 and re.fullmatch("[0-9a-f]{64}",meta["synthetic_exe_sha256"])
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def edit(name,transform):
    p=root/name;old=p.read_text();new=transform(old);assert old!=new;p.write_text(new)
def library(s):
    s=once(s,"private val runDirectGame355: (Uri, List<AndroidDirectBridge355.Document>, String) -> Map<String, Any>","private val runDirectGame355: (Uri, List<AndroidDirectBridge355.Document>, String, Boolean) -> Map<String, Any>")
    a='                "launchDirectGame355" -> {';b='                "launchAcceleratedGame353", "testAccelerated353" -> {'
    assert s.count(a)==s.count(b)==1
    i=s.index(a);j=s.index(b);assert i<j
    block=s[i:j]
    block=once(block,"                        android.app.AlertDialog.Builder(activity)",'''                        val graphicsChoice=android.widget.CheckBox(activity).apply {
                            text="Graphics inventory only (runs a fixed synthetic diagnostic, NOT the selected game)"
                            isChecked=false
                        }
                        android.app.AlertDialog.Builder(activity)''')
    block=once(block,'                            .setNegativeButton("Cancel",null)', '                            .setView(graphicsChoice)\n                            .setNegativeButton("Cancel",null)')
    block=once(block,'                            .setPositiveButton("Run direct") { _,_ ->\n                                accepted=true',
        '                            .setPositiveButton("Run direct") { _,_ ->\n                                val graphicsOnly=graphicsChoice.isChecked\n                                accepted=true')
    block=once(block,'runDirectGame355(grant,docs,entry)','runDirectGame355(grant,docs,entry,graphicsOnly)')
    return s[:i]+block+s[j:]
def activity(s):
    s=once(s,"private fun runDirectGame355(grant: android.net.Uri, documents: List<AndroidDirectBridge355.Document>, entry: String): Map<String, Any>",
        "private fun runDirectGame355(grant: android.net.Uri, documents: List<AndroidDirectBridge355.Document>, entry: String, graphicsDiagnostic360: Boolean): Map<String, Any>")
    return once(s,"verify,liveForeground,start,release,parent to meta,true,true,true,false,bridge).run()",
        "verify,liveForeground,start,release,parent to meta,true,true,true,false,bridge,graphicsDiagnostic360).run()")
def fixed(s):
    s=once(s,"    private val direct355: AndroidDirectBridge355? = null","    private val direct355: AndroidDirectBridge355? = null,\n    private val graphicsDiagnostic360: Boolean = false")
    s=once(s,"    private val trustedPin = if (direct355 != null)",
        f'    private val trustedPin = if (graphicsDiagnostic360) FixedProfile309.Pin({meta["trusted_bytes"]}L, "{meta["trusted_sha256"]}") else if (direct355 != null)')
    s=once(s,"            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)",
        "            check(!graphicsDiagnostic360 || (direct355 != null && accelerated353 && !fixture353)) { \"Unreviewed graphics diagnostic profile\" }\n            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)")
    s=once(s,'stageAsset(if (direct355 != null) "library355/trusted-direct.bin"','stageAsset(if (graphicsDiagnostic360) "library360/trusted-graphics.bin" else if (direct355 != null) "library355/trusted-direct.bin"')
    s=once(s,'            if (accelerated353) env["LD_LIBRARY_PATH"] = nativeDirectory.absolutePath',
        '            if (accelerated353) env["LD_LIBRARY_PATH"] = nativeDirectory.absolutePath\n            if (graphicsDiagnostic360) env["PLAYFORGE_PF348_TRACE"] = "1"')
    s=once(s,'                phases.add("PF355_ANDROID_METADATA_CONTROL_AND_DIRECT_SOURCE_OK")',
        '''                phases.add("PF355_ANDROID_METADATA_CONTROL_AND_DIRECT_SOURCE_OK")
                if (graphicsDiagnostic360) {
                    check(GraphicsInventory360.report(serial).startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE ")) { "Bounded graphics inventory incomplete" }
                    phases.add("PF360_ANDROID_SYNTHETIC_GRAPHICS_INVENTORY_OK")
                }''')
    m=re.findall(r"(?m)^        val log = if \(accelerated353\).*$",s)
    assert len(m)==1,m
    new=m[0].replace("val log =","val originalLog360 =",1)
    s=once(s,m[0],new+'\n        val log = if (graphicsDiagnostic360) GraphicsInventory360.report(rawLog) + "\\n\\n" + originalLog360 else originalLog360')
    return s
edit("GameLibrary301.kt",library)
edit("MainActivity.kt",activity)
edit("FixedSession315.kt",fixed)
print("PF360_EXACT_EXPLICIT_OPT_IN_SOURCE_PATCH_OK")
