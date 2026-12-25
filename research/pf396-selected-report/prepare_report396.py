#!/usr/bin/env python3
"""Only add concise report to selected desktop branch; no synthetic/default changes."""
import pathlib,hashlib,sys
p=pathlib.Path(sys.argv[1])
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=="5649f9cfd47d28dd64d16495fdb33e4f0ddeef316c88efca43e53f818c1a2e99"
s=b.decode()
old='else if(desktop393)DesktopCallbackEvidence394.report(rawLog)+"\\n\\n"+originalLog360 else originalLog360'
new='else if(desktop393)DesktopGameRoute395.conciseReport(rawLog)+"\\n"+DesktopCallbackEvidence394.report(rawLog)+"\\n\\n"+originalLog360 else originalLog360'
assert s.count(old)==1
s=s.replace(old,new)
assert s.replace(new,old)==b.decode()
p.write_text(s)
print("PF396_REPORT_ONLY_SELECTED_DESKTOP_HOOK_EXACT")
