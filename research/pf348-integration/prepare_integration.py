"""Prepare PF348 additive evidence integration; no build, sign or publication."""
from pathlib import Path
import sys
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise ValueError((a,s.count(a),n))
    return s.replace(a,b)
def transform(s):
    for a,b,n in [
        ("ccf0141986dd868883d4302a5a15088df3a9acb1ce8637ce624f3344932b8d70","181e872cd86a23bc55dabfdf247e234e6dcbc2d9a3962ed8e70197fcd5a0b565",1),
        ("2ce0554e7fdba94d663a191e635543f52aa591fb8a64b372ffa141357b956820","618b327479da2448771389a2482c9ffa1240c40b97b53dd9cd5ba40cc7be5ccf",1),
        ("17230284","17253012",2),
        ("f9ea4e1b06ce44d70131560f2988dd28e58a054123bb5c3f918ed24b93621587","cd3b8cdfeaa9584a902c64c61a6c69cb9485c79b239adcfd622b2af36c75d157",2),
        ("1bee9b874845ac045d7935becba4973e856c1dc65b77d768fa6c734fafa5cf96","2ce0554e7fdba94d663a191e635543f52aa591fb8a64b372ffa141357b956820",1),
        ("ANDROID_347_WINE_FL93","ANDROID_348_WINE_FL93",2),
        ("PF347_CANCELLED","PF348_CANCELLED",1),
        ('setTitle("PF347 · Wine VirGL FL9.3")','setTitle("PF348 · Wine VirGL FL9.3")',1),
        ("اختبار الرسم PF347 · Wine VirGL 9.3","اختبار الرسم PF348 · Wine VirGL 9.3",1),
        ("'PF347 · Wine VirGL 9.3 draw test'","'PF348 · Wine VirGL 9.3 draw test'",1),
        ("PF347_FIXED_MANUAL_PROBE_INTEGRATED","PF348_FIXED_MANUAL_PROBE_INTEGRATED",1)
    ]: s=edit(s,a,b,n)
    # Inject through runner transformation; only PF348 receives opt-in.
    anchor='    assert REF in s'
    # The inherited source is a Python transform not a generated Kotlin string.
    extra = '''    s=one(s,'put("LD_LIBRARY_PATH",dir.absolutePath)','put("LD_LIBRARY_PATH",dir.absolutePath)\\n                put("PLAYFORGE_PF348_TRACE","1")')
'''
    s=edit(s,anchor,anchor+'\n'+extra)
    anchor='        assert manifest[\'android_verified\'] is False'
    checks="""        assert manifest['source_guest_zip_sha256']=='ccf0141986dd868883d4302a5a15088df3a9acb1ce8637ce624f3344932b8d70'
        assert manifest['raw_gles_only_addition'] is True
        assert manifest['files']['pf348-gles']=='4f768c5b91eee876735a95c479271436a76a163826eb2f8c33f261790312e713'
        assert manifest['files']['libGLESv2.so.2']=='900efd9c7997b106d7738d3fef938f67da76940f38ade1abcde7df608ba1bd53'
"""
    s=edit(s,anchor,checks+anchor)
    # Preserve original proof requirements. Raw modes cannot substitute for Wine.
    gate='                lines.none { it.startsWith("PF344_STAGE_FAILED")'
    newgate=r'''                listOf("software","virgl").all { mode ->
                    val a = lines.indexOf("PF348_MODE_BEGIN $mode")
                    val b = lines.indexOf("PF348_MODE_END $mode")
                    if (a < 0 || b <= a || lines.count { it == "PF348_MODE_BEGIN $mode" } != 1 || lines.count { it == "PF348_MODE_END $mode" } != 1) false
                    else {
                        val section = lines.subList(a+1,b)
                        val renderer = section.filter { it.startsWith("PF348_RENDERER ") }
                        section.count { it == "PF348_MODE_EXIT $mode=0" } == 1 &&
                        renderer.size == 1 && (if (mode == "software") renderer[0].contains("llvmpipe",true) else renderer[0].contains("virgl",true) && renderer[0].contains("Adreno",true)) &&
                        listOf("FBO_CLEAR","UPLOAD","GPU_COPY","SINGLE","MRT").all { c -> section.count { it == "PF348_CASE $c PASS" } == 1 } &&
                        section.none { it.startsWith("PF348_CASE ") && it.endsWith(" FAIL") } &&
                        section.count { it == "PF348_RAW_GLES_RESULT failures=0; no Wine, Android GPU or game certification" } == 1
                    }
                } &&
                lines.any { it.startsWith("PF348_LINK ") && it.contains("status=1") } &&
                lines.any { it.startsWith("PF348_FRAGMENT_DECL ") && it.contains("fsout_c1") } &&
'''
    # Existing Kotlin body is embedded in triple-quoted Python string.
    s=edit(s,gate,newgate+gate)
    anchor='include(16) { it.startsWith("PF347_") }'
    # Summarize every raw mode and link declarations before truncated serial tail.
    s=edit(s,anchor,'include(64) { it.startsWith("PF348_MODE_") || it.startsWith("PF348_RENDERER ") || it.startsWith("PF348_CAPS ") || it.startsWith("PF348_CASE ") || it.startsWith("PF348_PIXELS ") || it.startsWith("PF348_GL_VERSION ") || it.startsWith("PF348_GLSL ") || it.startsWith("PF348_RAW_GLES_RESULT") }\\n                include(64) { it.startsWith("PF348_LINK ") || it.startsWith("PF348_FRAGMENT_DECL ") || it.startsWith("PF348_LINK_OUTPUT ") }\\n                '+anchor)
    for keep in ("SECURITY_REVIEW","wineCandidateBusy","PF344_STAGE_FAILED","PF342_FL93_FXC_READBACK_OK","PF342_RGBA_BEGIN","PF347_CONTROL_COUNT","PF346_CONTROL_COUNT","sha(source)==sourceDigest","unchanged && lines.any","PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits"):
        if keep not in s: raise ValueError("missing original safeguard: "+keep)
    compile(s,"integrate.py","exec")
    return s
if __name__=="__main__":
    p=Path(sys.argv[1])
    p.write_text(transform(p.read_text()))
    print("PF348_PINNED_ANDROID_TRANSFORM_OK")
