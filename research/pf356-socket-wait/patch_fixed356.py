#!/usr/bin/env python3
"""Only append sanitized transport stage/counters to PF355 exact generated Android report."""
import pathlib,sys
p=pathlib.Path(sys.argv[1])
s=p.read_text()
old='                directReader355?.join(1000)\n            }\n            reader?.join(1000)'
new='                directReader355?.join(1000)\n                phases.add(direct355.diagnosticReport356())\n            }\n            reader?.join(1000)'
assert s.count(old)==1, "Exact direct-session report anchor missing"
p.write_text(s.replace(old,new))
assert p.read_text().replace(new,old)==s
print("PF356_EXACT_FIXED_SESSION_REPORT_ONLY_PATCH_OK")
