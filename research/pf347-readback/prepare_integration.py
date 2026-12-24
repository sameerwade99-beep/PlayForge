"""PF347 pinned integration from the reviewed PF346 transform. No bypasses."""
from pathlib import Path
import sys
def edit(s,a,b,n=1):
    if s.count(a)!=n: raise ValueError((a,s.count(a),n))
    return s.replace(a,b)
def transform(s):
    for a,b,n in [
        ("ae7b9b33ef94484b074e862c0f1e64f790b1a272f0f2ddad6d4ac7480c1bed31","ccf0141986dd868883d4302a5a15088df3a9acb1ce8637ce624f3344932b8d70",1),
        ("1bee9b874845ac045d7935becba4973e856c1dc65b77d768fa6c734fafa5cf96","2ce0554e7fdba94d663a191e635543f52aa591fb8a64b372ffa141357b956820",1),
        ("17228338","17230284",2),
        ("1af0eadcdd4e5e83c588c4031f353b3c8dc4d01bf5748f8ec0829551701532ff","f9ea4e1b06ce44d70131560f2988dd28e58a054123bb5c3f918ed24b93621587",2),
        ("07e37dd7d84a0b3504faeebbb32f1baf4f5617f4afa63217b07537e718280814","ae7b9b33ef94484b074e862c0f1e64f790b1a272f0f2ddad6d4ac7480c1bed31",1),
        ("e349ccef290c6f6e595db067cc0da6fb655f33696ad9393f8a5d827fbca7e9d3","1bee9b874845ac045d7935becba4973e856c1dc65b77d768fa6c734fafa5cf96",1),
        ("3924754bfeb9c06c2cfd961d8c93e240e507eaf77aa75e96e60a2dc85e73af6e","4baad04cfcaf81de92d25c02a06e2f174cd2fc61d70e0ebfd23af34bc8843ff2",1),
        ("eedb804a35e876c16e2e51270f015135b5bcc8371bba68cf6ae0804224bc74c1","029ffb11ac4ad39fcec312b60f748f8531defac5e8f711fe6e2a0fbb3e66dba3",1),
        ("ANDROID_346_WINE_FL93","ANDROID_347_WINE_FL93",2),
        ("PF346_CANCELLED","PF347_CANCELLED",1),
        ('setTitle("PF346 · Wine VirGL FL9.3")','setTitle("PF347 · Wine VirGL FL9.3")',1),
        ("اختبار الرسم PF346 · Wine VirGL 9.3","اختبار الرسم PF347 · Wine VirGL 9.3",1),
        ("'PF346 · Wine VirGL 9.3 draw test'","'PF347 · Wine VirGL 9.3 draw test'",1),
        ("PF346_FIXED_MANUAL_PROBE_INTEGRATED","PF347_FIXED_MANUAL_PROBE_INTEGRATED",1)
    ]: s=edit(s,a,b,n)
    anchor='include(16) { it.startsWith("PF346_") }'
    s=edit(s,anchor,'include(16) { it.startsWith("PF347_") }\\n                '+anchor)
    gate='                lines.none { it.startsWith("PF344_STAGE_FAILED")'
    s=edit(s,gate,'                listOf("CPU_TEXTURE","CPU_BUFFER").all { stage -> lines.count { it == "PF347_CONTROL_COUNT=1 stage=$stage" }==1 } &&\\n                lines.count { it == "PF347_CPU_LOCAL mismatch=0 zero=0" }==1 &&\\n'+gate)
    for preserved in ("1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634","SECURITY_REVIEW","wineCandidateBusy","PF344_STAGE_FAILED","PF342_FL93_FXC_READBACK_OK","PF342_RGBA_BEGIN","PF342_RGBA_","PF345_PIXEL","PF346_CONTROL_COUNT","sha(source)==sourceDigest","unchanged && lines.any"):
        if preserved not in s: raise ValueError("missing original safeguard: "+preserved)
    compile(s,"integrate.py","exec")
    return s
if __name__=="__main__":
    p=Path(sys.argv[1])
    p.write_text(transform(p.read_text()))
    print("PF347_PINNED_ANDROID_TRANSFORM_OK")
