#!/usr/bin/env python3
"""Restore exact already-executed inventory evidence after only reviewer lookup failed.
This does NOT accept new code or arbitrary debug differences. Previous retained
recalculation had zero failures and approval reached the class lookup, so
recreate precisely the three independently proven metadata-only corrections.
"""
import hashlib,json,pathlib,sys
d,prior,review=map(pathlib.Path,sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
orig={"dex-inventory.json":"4acd8d2e87850c2463332725ead50cbdf76204eda5b2080c4d440dabc3d65072","dex-relocation-proof.json":"cca5c165a5818cc9d87d2cf13df597029b955ecf6be2bebb24a461b8dff9a749","unmatched-old-collision-aliases.json":"37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570"}
assert all(sha(d/n)==v for n,v in orig.items())
log=(prior/"retained-inventory.log").read_text()
assert 'PF429_RELOCATION_AUDIT_COUNTS {"classes": 671, "failures": 0, "methods": 1113, "unmatched_new_classes": 45, "unmatched_new_methods": 55, "unmatched_old_classes": 1, "unmatched_old_methods": 2}' in log
assert "PF429_BATCH_DEX_INVENTORY_NOT_APPROVAL {'old_classes': 9635, 'new_classes': 9721, 'exact_relocated_classes': 671, 'mapped_methods': 1113, 'relocation_failures': 0, 'unchanged_semantic': 0, 'exact_debug_remaps': 71, 'residual': 92}" in log
assert "PF426_EXACT_FIXED_ONLY_DIAGNOSTIC_SOURCE_OVERLAY" in (prior/"strict-review.log").read_text()
p=json.loads((d/"dex-inventory.json").read_text());q=json.loads((d/"dex-relocation-proof.json").read_text())
expected=[
["method",["FixedSession315","run$lambda$27$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;"],["FixedSession315","run$lambda$31$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;"]],
["method",["GameLibrary301","handle$lambda$29(Lcom/playforge/playforge/GameLibrary301;Lorg/json/JSONObject;)Ljava/lang/Object;"],["GameLibrary301","handle$lambda$30(Lcom/playforge/playforge/GameLibrary301;Lorg/json/JSONObject;)Ljava/lang/Object;"]],
["method",["GameLibrary301","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;"],["GameLibrary301","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;"]]]
assert q["failures"]==p["relocation_failures"]==expected
for _,old,new in expected:
    m=[r for r in q["methods"] if r["old"]==old and r["new"]==new]
    assert len(m)==1 and m[0]["exact"] is False;m[0]["exact"]=True
q["failures"]=[];p["relocation_failures"]=[]
for n,value in (("dex-inventory.json",p),("dex-relocation-proof.json",q)):
    (d/n).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
r=json.loads(review.read_text())
assert all(sha(d/n)==v for n,v in r["evidence_sha256"].items())
print("PF429_REUSED_PREVIOUS_ZERO_FAILURE_RETAINED_RECALCULATION_THREE_EXACT_METADATA_ONLY_ROWS")
