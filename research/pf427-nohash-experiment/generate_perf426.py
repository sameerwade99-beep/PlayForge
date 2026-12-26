#!/usr/bin/env python3
"""Generate isolated PFP2 no-integrity parser from exact approved PF425 source.
No original file mutation, no production import, no signed APK."""
import hashlib,pathlib,sys
src,dst=map(pathlib.Path,sys.argv[1:])
b=src.read_bytes();assert hashlib.sha256(b).hexdigest()=="846d6219e358d671db022dce102ac97bda346b0ff18c41c1e2347c40c330b09a"
t=b.decode()
def one(a,b):
    global t
    assert t.count(a)==1,(a,t.count(a));t=t.replace(a,b)
one("final class LiveDelta415 {","final class LiveDeltaPerf426 {")
one("MAGIC=0x50465332","MAGIC=0x50465032")
one('throw fail("PFS2 header invalid")','throw fail("PFP2 header invalid")')
one("h.get(baseSha);h.get(fullSha);","h.get(baseSha);h.get(fullSha);\n            if(!allZero(baseSha)||!allZero(fullSha))throw fail(\"PFP2 digest fields must be zero\");")
one('                if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Keyframe digest mismatch");\n','')
one('                    if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Delta reconstruction digest mismatch");\n','')
one("    /** Immutable, bounded presentation metadata; no RGB/digest exposure. */","    /** PERF_NOHASH ONLY: structurally parsed pixels. No integrity certification. */")
one("it after constructing this fully digest-verified Frame.","it after constructing this structurally parsed, unverified Frame.")
one("immediately prior verified frame. Every reset/key/nonadjacent","immediately prior parsed frame. Every reset/key/nonadjacent")
one("base gets a full replay, including a verified static delta.","base gets a full replay, including a parsed static delta.")
one("// Full digest is mandatory above before dirty metadata escapes.","// Experimental PFP2: structural checks only; no payload integrity verified.")
one("/** PF415: one in-flight full-resolution keyframe or exact bounded 64x64","/** PERF_NOHASH isolated PFP2 diagnostic; no integrity assurance.\n * One in-flight full-resolution keyframe or exact bounded 64x64")
assert "LiveFrame414.hash(" not in t and "MessageDigest.isEqual(baseSha,base.digest)" in t and "MessageDigest.isEqual(fullSha,base.digest)" in t
assert "0x50465332" not in t
with dst.open("x") as f:f.write(t)
print("PF426_ISOLATED_PFP2_PARSER_SOURCE",hashlib.sha256(t.encode()).hexdigest())
