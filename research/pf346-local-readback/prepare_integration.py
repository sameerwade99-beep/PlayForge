"""PF346 pinned Android integration from the reviewed PF345 transform."""
import sys
from pathlib import Path
OLD_ZIP="07e37dd7d84a0b3504faeebbb32f1baf4f5617f4afa63217b07537e718280814"
OLD_GUEST="e349ccef290c6f6e595db067cc0da6fb655f33696ad9393f8a5d827fbca7e9d3"
NEW_ZIP="ae7b9b33ef94484b074e862c0f1e64f790b1a272f0f2ddad6d4ac7480c1bed31"
NEW_GUEST="1bee9b874845ac045d7935becba4973e856c1dc65b77d768fa6c734fafa5cf96"
OLD_GUI="456f90c103cff49420d1175162983d469392dbbd947478a5de9f3a29e8967dc8"
NEW_GUI="1af0eadcdd4e5e83c588c4031f353b3c8dc4d01bf5748f8ec0829551701532ff"
REF="1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
def edit(s,old,new,n=1):
    if s.count(old)!=n:raise ValueError((old,s.count(old),n))
    return s.replace(old,new)
def transform(s):
    for old,new,n in [
       (OLD_ZIP,NEW_ZIP,1),(OLD_GUEST,NEW_GUEST,1),
       ("17226758","17228338",2),(OLD_GUI,NEW_GUI,2),
       ("41a9ad78083687cd5cb7ccd83726f5584628a6b71e4089b52e323486ebc302d2",OLD_ZIP,1),
       ("57ad3e56204ad327228c1290c4387788b0b38c31d3bb1635abbd19c9c7c2e737",OLD_GUEST,1),
       ("ANDROID_345_WINE_FL93","ANDROID_346_WINE_FL93",2),
       ("PF345_CANCELLED","PF346_CANCELLED",1),
       ('setTitle("PF345 · Wine VirGL FL9.3")','setTitle("PF346 · Wine VirGL FL9.3")',1),
       ("اختبار الرسم PF345 · Wine VirGL 9.3","اختبار الرسم PF346 · Wine VirGL 9.3",1),
       ("'PF345 · Wine VirGL 9.3 draw test'","'PF346 · Wine VirGL 9.3 draw test'",1),
       ("PF345_FIXED_MANUAL_PROBE_INTEGRATED","PF346_FIXED_MANUAL_PROBE_INTEGRATED",1),
    ]:s=edit(s,old,new,n)
    s=edit(s,'include(4) { it.startsWith("PF345_PIXEL") }','include(16) { it.startsWith("PF346_") }\\n                include(4) { it.startsWith("PF345_PIXEL") }')
    gate='                lines.none { it.startsWith("PF344_STAGE_FAILED")'
    s=edit(s,gate,'                listOf("CPU_STAGING","CLEAR_FENCED","GPU_UPLOAD_FENCED").all { stage -> lines.count { it == "PF346_CONTROL_COUNT=1 stage=$stage" }==1 } &&\\n'+gate)
    anchor="        assert manifest['android_verified'] is False"
    s=edit(s,anchor,"        assert manifest['source_software_evidence_sha256']=='3924754bfeb9c06c2cfd961d8c93e240e507eaf77aa75e96e60a2dc85e73af6e'\n        assert manifest['files']['pf342.exe']=='eedb804a35e876c16e2e51270f015135b5bcc8371bba68cf6ae0804224bc74c1'\n"+anchor)
    for preserved in (REF,"SECURITY_REVIEW","wineCandidateBusy","PF344_STAGE_FAILED","PF342_FL93_FXC_READBACK_OK","PF342_RGBA_BEGIN","PF342_RGBA_","PF345_PIXEL","sha(source)==sourceDigest","unchanged && lines.any"):
        if preserved not in s:raise ValueError("missing original evidence or safeguard: "+preserved)
    compile(s,"integrate.py","exec")
    return s

if __name__=="__main__":
    f=Path(sys.argv[1])
    s=transform(f.read_text())
    f.write_text(s)
    print("PF346_PINNED_ANDROID_TRANSFORM_OK: exact original gates preserved; APK not yet built.")
