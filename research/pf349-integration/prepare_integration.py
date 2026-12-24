"""PF349 exact continuation of validated PF348 manual runner. No safety or Wine gate changes."""
from pathlib import Path
import sys
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise ValueError((a,s.count(a),n))
    return s.replace(a,b)
def transform(s):
    for a,b,n in [
        ("181e872cd86a23bc55dabfdf247e234e6dcbc2d9a3962ed8e70197fcd5a0b565","5a581cfd9ecbe5ecbfa7ccd3c405e00e22a0d48fe9f5eb30a4b460f4e89de41b",1),
        ("618b327479da2448771389a2482c9ffa1240c40b97b53dd9cd5ba40cc7be5ccf","97bf9bc6b7277e9ee3ca938fa13d6299bce1d05fcb5eea2241e0b494b2f261f7",1),
        ("17253012","17255513",2),
        ("ccf0141986dd868883d4302a5a15088df3a9acb1ce8637ce624f3344932b8d70","181e872cd86a23bc55dabfdf247e234e6dcbc2d9a3962ed8e70197fcd5a0b565",1),
        ("2ce0554e7fdba94d663a191e635543f52aa591fb8a64b372ffa141357b956820","618b327479da2448771389a2482c9ffa1240c40b97b53dd9cd5ba40cc7be5ccf",1),
        ("4f768c5b91eee876735a95c479271436a76a163826eb2f8c33f261790312e713","9f9efac30cc23a7f8f534949c286ca5d633f258b3207091a3aaa27bb357f836d",1),
        ("ANDROID_348_WINE_FL93","ANDROID_349_WINE_FL93",2),
        ("PF348_CANCELLED","PF349_CANCELLED",1),
        ('setTitle("PF348 · Wine VirGL FL9.3")','setTitle("PF349 · Wine VirGL FL9.3")',1),
        ("اختبار الرسم PF348 · Wine VirGL 9.3","اختبار الرسم PF349 · Wine VirGL 9.3",1),
        ("'PF348 · Wine VirGL 9.3 draw test'","'PF349 · Wine VirGL 9.3 draw test'",1),
        ("PF348_FIXED_MANUAL_PROBE_INTEGRATED","PF349_FIXED_MANUAL_PROBE_INTEGRATED",1),
        ("PF348_RAW_GLES_RESULT","PF349_RAW_GLES_RESULT",2)
    ]:s=edit(s,a,b,n)
    a="        assert manifest['raw_gles_only_addition'] is True"
    s=edit(s,a,a+"\n        assert manifest['pf349_mrt_matrix'] is True\n        assert manifest['only_guest_payload_changed']=='pf-overlay/pf-7zip/pf348-gles'\n        assert manifest['original_pf348_raw_probe_sha256']=='4f768c5b91eee876735a95c479271436a76a163826eb2f8c33f261790312e713'")
    a='listOf("FBO_CLEAR","UPLOAD","GPU_COPY","SINGLE","MRT").all { c -> section.count { it == "PF348_CASE $c PASS" } == 1 } &&'
    b='listOf("FBO_CLEAR","UPLOAD","GPU_COPY","SINGLE","MRT","DUAL_SOURCE","DUAL_OUT_OF_RANGE_REJECTED").all { c -> section.count { it == "PF348_CASE $c PASS" } == 1 } &&\n                        listOf("IMPLICIT_INDEX0","LOCATION1_ONLY","EXPLICIT_INDEX0","API_INDEX0","DISABLED_TARGET1").all { c -> section.count { it == "PF349_CASE $c PASS" } == 1 } &&'
    s=edit(s,a,b)
    a='section.none { it.startsWith("PF348_CASE ") && it.endsWith(" FAIL") }'
    s=edit(s,a,'section.none { (it.startsWith("PF348_CASE ") || it.startsWith("PF349_CASE ")) && it.endsWith(" FAIL") }')
    a='lines.any { it.startsWith("PF348_FRAGMENT_DECL ") && it.contains("fsout_c1") } &&'
    s=edit(s,a,a+'\n                lines.any { it.startsWith("PF349_BIND ") && it.contains("mode=ordinary loc=1 index=0 name=fsout_c1") } &&\n                lines.any { it.startsWith("PF349_BIND ") && it.contains("mode=dual loc=0 index=1 name=fsout_c1") } &&')
    a='include(64) { it.startsWith("PF348_LINK ") || it.startsWith("PF348_FRAGMENT_DECL ") || it.startsWith("PF348_LINK_OUTPUT ") }'
    s=edit(s,a,a+'\\n                include(80) { it.startsWith("PF349_BIND ") || it.startsWith("PF349_LINK_INDEX ") || it.startsWith("PF349_DRAW_BUFFERS ") }')
    hook='    assert \'feature=a100\' not in s'
    kotlin=r'''            val pf349Modes = buildString {
                for (mode in listOf("software","virgl")) {
                    val a=lines.indexOf("PF348_MODE_BEGIN $mode")
                    val b=lines.indexOf("PF348_MODE_END $mode")
                    if (a>=0 && b>a) {
                        append("PF349_MODE_EVIDENCE $mode\n")
                        lines.subList(a+1,b).filter {
                            it.startsWith("PF348_RENDERER ") || it.startsWith("PF348_CAPS ") ||
                            it.startsWith("PF348_CASE ") || it.startsWith("PF349_CASE ") ||
                            it.startsWith("PF349_ROUTE_RESULT ") || it.startsWith("PF349_ROUTE ") ||
                            it.startsWith("PF348_PIXELS MRT") || it.startsWith("PF348_PIXELS PF349_") ||
                            it.startsWith("PF349_RAW_GLES_RESULT") || it.startsWith("PF348_MODE_EXIT ")
                        }.take(48).forEach { append("PF349_MODE $mode | "+it.take(256)+"\n") }
                    }
                }
            }
'''
    statement="    s=one(s,'            val summary = lines.filterIndexed',"+repr(kotlin+"            val summary = lines.filterIndexed")+")\n"
    statement+="    s=one(s,'${details}Wine renderer:', '${pf349Modes}${details}Wine renderer:')\n"
    s=edit(s,hook,statement+hook)
    for keep in ("SECURITY_REVIEW","wineCandidateBusy","PF344_STAGE_FAILED","PF342_FL93_FXC_READBACK_OK","PF342_RGBA_BEGIN","PF347_CONTROL_COUNT","PF346_CONTROL_COUNT","sha(source)==sourceDigest","unchanged && lines.any","PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits", 'put("PLAYFORGE_PF348_TRACE","1")'):
        if keep not in s: raise ValueError("missing prior safeguard: "+keep)
    compile(s,"integrate.py","exec")
    return s
if __name__=="__main__":
    p=Path(sys.argv[1]);p.write_text(transform(p.read_text()))
    print("PF349_PINNED_ANDROID_TRANSFORM_OK")
