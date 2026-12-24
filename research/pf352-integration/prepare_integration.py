"""PF352 integrate the actual tablet-proven PF351 renderer and exact additive PF349 Wine guest.
All original Wine/CPU/ordered RGBA/disk/security gates remain required."""
from pathlib import Path
import sys
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise ValueError((a,s.count(a),n))
    return s.replace(a,b)
def transform(s):
    for a,b,n in [
        ("5a581cfd9ecbe5ecbfa7ccd3c405e00e22a0d48fe9f5eb30a4b460f4e89de41b","c9487b687044b0f5ac6770b85164de9c134a99fc804d55931e1ee52486f7a6f8",1),
        ("97bf9bc6b7277e9ee3ca938fa13d6299bce1d05fcb5eea2241e0b494b2f261f7","9ea318e140274511706a9cf97145e57be2f4624a07a8adfae8c9055dd956abb0",1),
        ("17255513","17255914",2),
        ("181e872cd86a23bc55dabfdf247e234e6dcbc2d9a3962ed8e70197fcd5a0b565","5a581cfd9ecbe5ecbfa7ccd3c405e00e22a0d48fe9f5eb30a4b460f4e89de41b",1),
        ("618b327479da2448771389a2482c9ffa1240c40b97b53dd9cd5ba40cc7be5ccf","97bf9bc6b7277e9ee3ca938fa13d6299bce1d05fcb5eea2241e0b494b2f261f7",1),
        ("9f9efac30cc23a7f8f534949c286ca5d633f258b3207091a3aaa27bb357f836d","ebe90613e414b1051d22a27d912a3a612cce9dc3ea4b5bc44c33d1928fd279f8",1),
        ("ANDROID_349_WINE_FL93","ANDROID_352_WINE_FL93",2),
        ("PF349_CANCELLED","PF352_CANCELLED",1),
        ('setTitle("PF349 · Wine VirGL FL9.3")','setTitle("PF352 · Wine VirGL FL9.3")',1),
        ("اختبار الرسم PF349 · Wine VirGL 9.3","اختبار الرسم PF352 · Wine VirGL 9.3",1),
        ("'PF349 · Wine VirGL 9.3 draw test'","'PF352 · Wine VirGL 9.3 draw test'",1),
        ("PF349_FIXED_MANUAL_PROBE_INTEGRATED","PF352_FIXED_MANUAL_PROBE_INTEGRATED",1)
    ]: s=edit(s,a,b,n)
    a="        assert manifest['pf349_mrt_matrix'] is True"
    s=edit(s,a,a+"\n        assert manifest['pf352_dual_state_transition'] is True\n        assert manifest['original_pf349_raw_probe_sha256']=='9f9efac30cc23a7f8f534949c286ca5d633f258b3207091a3aaa27bb357f836d'")
    a='listOf("IMPLICIT_INDEX0","LOCATION1_ONLY","EXPLICIT_INDEX0","API_INDEX0","DISABLED_TARGET1").all { c -> section.count { it == "PF349_CASE $c PASS" } == 1 } &&'
    s=edit(s,a,a+'\n                        section.count { it == "PF351_CASE DUAL_STATE_TRANSITION PASS" } == 1 &&')
    s=edit(s,'(it.startsWith("PF348_CASE ") || it.startsWith("PF349_CASE "))','(it.startsWith("PF348_CASE ") || it.startsWith("PF349_CASE ") || it.startsWith("PF351_CASE "))')
    a='lines.any { it.startsWith("PF349_BIND ") && it.contains("mode=ordinary loc=1 index=0 name=fsout_c1") } &&\n                lines.any { it.startsWith("PF349_BIND ") && it.contains("mode=dual loc=0 index=1 name=fsout_c1") } &&'
    b='lines.any { it.startsWith("PF351_VARIANT ") && it.contains("mode=ordinary key_dual=0") } &&\n                lines.any { it.startsWith("PF351_VARIANT ") && it.contains("mode=dual key_dual=1") } &&\n                lines.any { it.startsWith("PF348_FRAGMENT_DECL ") && it.replace(" ","").contains("layout(location=1)out") && it.contains("fsout_c1") } &&\n                lines.any { it.startsWith("PF351_EXTENSION ") && it.contains("GL_EXT_blend_func_extended") } &&'
    s=edit(s,a,b)
    s=edit(s,'include(80) { it.startsWith("PF349_BIND ") || it.startsWith("PF349_LINK_INDEX ") || it.startsWith("PF349_DRAW_BUFFERS ") }','include(80) { it.startsWith("PF351_VARIANT ") || it.startsWith("PF351_EXTENSION ") || it.startsWith("PF351_LINK_ERROR ") }')
    s=edit(s,'it.startsWith("PF348_CASE ") || it.startsWith("PF349_CASE ") || it.startsWith("PF349_ROUTE_RESULT ")','it.startsWith("PF348_CASE ") || it.startsWith("PF349_CASE ") || it.startsWith("PF351_CASE ") || it.startsWith("PF349_ROUTE_RESULT ")')
    s=edit(s,'it.startsWith("PF348_PIXELS PF349_") ||','it.startsWith("PF348_PIXELS PF349_") || it.startsWith("PF348_PIXELS PF351_") ||')
    s=edit(s,'.take(48).forEach { append("PF349_MODE ','.take(64).forEach { append("PF352_MODE ')
    s=edit(s,'PF349_MODE_EVIDENCE','PF352_MODE_EVIDENCE')
    for keep in ("SECURITY_REVIEW","wineCandidateBusy","PF344_STAGE_FAILED","PF342_FL93_FXC_READBACK_OK","PF342_RGBA_BEGIN","PF347_CONTROL_COUNT","PF346_CONTROL_COUNT","sha(source)==sourceDigest","unchanged && lines.any","PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits",'put("PLAYFORGE_PF348_TRACE","1")'):
        assert keep in s,keep
    assert "PF349_BIND " not in s and "PF351_CASE DUAL_STATE_TRANSITION PASS" in s
    compile(s,"integrate.py","exec")
    return s
if __name__=="__main__":
    p=Path(sys.argv[1]);p.write_text(transform(p.read_text()))
    print("PF352_PINNED_ANDROID_TRANSFORM_OK")
