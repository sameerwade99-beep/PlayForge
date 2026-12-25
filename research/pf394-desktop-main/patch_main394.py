"""PF394 main app continues explicit desktop synthetic mode only using newly reviewed module.
Radio style patch runs first, old native GLES and original game launch unchanged."""
import hashlib,pathlib,sys,xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1]);manifest=pathlib.Path(sys.argv[2])
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def edit(n,h,f):
    p=root/n;raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==h,n
    v=f(raw.decode());assert v!=raw.decode();p.write_text(v)
def module(s):
    for a,b in (
      ('"com.playforge.diagnostics.desktop392"','"com.playforge.diagnostics.desktop394"'),
      ('versionCode = 392L','versionCode = 394L'),
      ('"libplayforge_qemu_desktop392.so"','"libplayforge_qemu_desktop394.so"'),
      ('apkBytes=27099690L','apkBytes=27103786L'),
      ('15e3782c0fd30f7e1cc5163ff0a900e5a045858fc63c116762d024c5238786cb','92713b8248910a096e02cb33bdba7a516ab005850c93382d3fb3ffe37f6764da'),
      ('123c95f8365b72db94e89921daf51a0f5fa917154b866cb51ea21b4e11118733','dd11002cb60bbc17aaf05b42835960e0e529f94e5d275b345aa3a3eafcd6b663'),
      ('Desktop GLX 392','Desktop GLX 394'),
      ('PF392 exact signed APK','PF394 exact signed APK'),
      ('PF392 signed installed APK','PF394 signed installed APK')):
        s=once(s,a,b)
    return s
def fixed(s):
    s=once(s,'PF393_ANDROID_EXACT_PF392_APK_CERT_VERSION_NATIVE_HASH_OK','PF394_ANDROID_EXACT_PF394_APK_CERT_VERSION_NATIVE_HASH_OK')
    for mark in ('PRIVATE_ZINK_DESKTOP_NORP_SELECTED','DESKTOP_NATIVE_AND_GUEST_ROUTE_READY','WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION'):
        s=once(s,'PF393_ANDROID_'+mark,'PF394_ANDROID_'+mark)
    s=once(s,'                        DesktopRoute393.requireRoute(serial)','''                        DesktopCallbackEvidence394.requireProof(raw)
                        phases.add("PF394_ANDROID_DESKTOP_CALLBACK_TWO_ACTUAL_CONTEXTS_OK")
                        DesktopRoute393.requireRoute(serial)''')
    s=once(s,'(if(desktop393)DesktopRoute393.report(rawLog)+"\\n\\n" else "")',
           '(if(desktop393)DesktopCallbackEvidence394.report(rawLog)+"\\n"+DesktopRoute393.report(rawLog)+"\\n\\n" else "")')
    return s
def library(s):
    return once(s,'Graphics inventory + Zink Desktop Adreno (PF392 required, no game scan)','Graphics inventory + Zink Desktop Adreno (PF394 required, no game scan)')
edit("DesktopModule393.kt","da47906a747e19921b79065693f4f7ee12951b876dd0bea26d353e1bc166370c",module)
edit("FixedSession315.kt","97bad0c7da9015eed9b5f548d32c1552a3a04dd5763e9f3c30b0fe0f9a1e17f1",fixed)
edit("GameLibrary301.kt","21f45c90d126b31286769a02bb91d78e50c5a842058b6bd76f8df4f14a269f4e",library)
old=manifest.read_text();tree=ET.fromstring(old);ns="{http://schemas.android.com/apk/res/android}"
before='        <package android:name="com.playforge.diagnostics.desktop392" />'
new=once(old,before,before+'\n        <package android:name="com.playforge.diagnostics.desktop394" />')
after=ET.fromstring(new);q=after.find("queries");m=[e for e in q if e.tag=="package" and e.attrib.get(ns+"name")=="com.playforge.diagnostics.desktop394"];assert len(m)==1
q.remove(m[0])
def shape(e):return (e.tag,sorted(e.attrib.items()),(e.text or "").strip(),[shape(c) for c in e])
assert shape(tree)==shape(after)
manifest.write_text(new)
print("PF394_MAIN_EXACT_NEW_MODULE_CALLBACK_AND_VISIBLE_DIALOG_ONLY")
