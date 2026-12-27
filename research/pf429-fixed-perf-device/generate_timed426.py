#!/usr/bin/env python3
"""Source-only experimental timing clones from exact PF425 Java.
The original PFS2 source is never written. PFP2 clone uses no full sender digest.
"""
import hashlib,pathlib,sys
src,dst=map(pathlib.Path,sys.argv[1:]);b=src.read_bytes()
assert hashlib.sha256(b).hexdigest()=="846d6219e358d671db022dce102ac97bda346b0ff18c41c1e2347c40c330b09a"
for mode,cls in (("PFS2","LiveDeltaCalTimed426"),("PFP2","LiveDeltaPerfTimed426")):
    t=b.decode()
    def one(a,z):
        nonlocal_dummy=None
        global t
        assert t.count(a)==1,(mode,a,t.count(a));t=t.replace(a,z)
    one("final class LiveDelta415 {",f"final class {cls} {{")
    one("/** PF415: one in-flight full-resolution keyframe or exact bounded 64x64",f"/** PF426 isolated {mode} timing clone; not production or game FPS.\n * One in-flight full-resolution keyframe or exact bounded 64x64")
    one("        private final byte[] rgb,digest;","        private final byte[] rgb,digest;\n        final PerfReadTiming426.Snapshot timing;")
    one("int changedTiles,int[] dirtyIds){","int changedTiles,int[] dirtyIds,PerfReadTiming426.Snapshot timing){")
    one("this.kind=kind;this.changedTiles=changedTiles;this.dirtyIds=dirtyIds;","this.kind=kind;this.changedTiles=changedTiles;this.dirtyIds=dirtyIds;this.timing=timing;")
    one("        void copyArgb(int[] out){","        byte[] observerSha(){return LiveFrame414.hash(rgb);}\n        int centerTag(){int p=(360*WIDTH+640)*3,r=rgb[p]&255,g=rgb[p+1]&255,b=rgb[p+2]&255;return Math.abs(r-26)<=2&&Math.abs(g-51)<=2&&Math.abs(b-204)<=2 ? 1 : Math.abs(r)<=2&&Math.abs(g-191)<=2&&Math.abs(b-26)<=2 ? 2 : 0;}\n        void copyArgb(int[] out){")
    one("int offset,int count)throws IOException{","int offset,int count,PerfReadTiming426 timer)throws IOException{")
    one("int n=in.read(b,offset,end-offset);","int n=timer.read(in,b,offset,end-offset);")
    one("        active();if(pending!=null)","        PerfReadTiming426 timer=new PerfReadTiming426();\n        active();if(pending!=null)")
    one("readFully(in,header,0,HEADER);","readFully(in,header,0,HEADER,timer);")
    one("rgb=new byte[RGB];readFully(in,rgb,0,RGB);","long rebuild=timer.now();rgb=new byte[RGB];timer.reconstruct(rebuild);readFully(in,rgb,0,RGB,timer);")
    one("rgb=base.rgb; // Immutable internal array; a legal unchanged frame needs no copy.","long rebuild=timer.now();rgb=base.rgb;timer.reconstruct(rebuild); // Immutable prior buffer")
    one("rgb=Arrays.copyOf(base.rgb,RGB);","long rebuild=timer.now();rgb=Arrays.copyOf(base.rgb,RGB);timer.reconstruct(rebuild);")
    one("readFully(in,packed,0,payload);","readFully(in,packed,0,payload,timer);\n                    rebuild=timer.now();")
    one('if(packet.hasRemaining())throw fail("Trailing delta data");','if(packet.hasRemaining())throw fail("Trailing delta data");\n                    timer.reconstruct(rebuild);')
    if mode=="PFP2":
        one("MAGIC=0x50465332","MAGIC=0x50465032")
        one('throw fail("PFS2 header invalid")','throw fail("PFP2 header invalid")')
        one("h.get(baseSha);h.get(fullSha);","h.get(baseSha);h.get(fullSha);\n            if(!allZero(baseSha)||!allZero(fullSha))throw fail(\"PFP2 digest fields must be zero\");")
        one('                if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Keyframe digest mismatch");\n','')
        one('                    if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Delta reconstruction digest mismatch");\n','')
        one("it after constructing this fully digest-verified Frame.","it after constructing this structurally parsed, unverified Frame.")
        one("immediately prior verified frame. Every reset/key/nonadjacent","immediately prior parsed frame. Every reset/key/nonadjacent")
        one("base gets a full replay, including a verified static delta.","base gets a full replay, including a parsed static delta.")
        one("// Full digest is mandatory above before dirty metadata escapes.","// Experimental PFP2: structural checks only; no payload integrity verified.")
        assert "timer.verified(" not in t
    else:
        one('if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Keyframe digest mismatch");','long checkStart=timer.now();\n                if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Keyframe digest mismatch");timer.verified(checkStart);')
        one('if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Delta reconstruction digest mismatch");','long checkStart=timer.now();\n                    if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Delta reconstruction digest mismatch");timer.verified(checkStart);')
    one("pending=new Frame(seq,rgb,fullSha,payload,kind,count,dirtyIds);","pending=new Frame(seq,rgb,fullSha,payload,kind,count,dirtyIds,timer.finish());")
    f=dst/(cls+".java");assert not f.exists();f.write_text(t);print(cls,hashlib.sha256(f.read_bytes()).hexdigest())
