#!/usr/bin/env python3
"""PF408 diagnostic-only source additions on exact reviewed PF406 candidate.
Preserve original mprotect flags, success tracking, return and errno; never
retry or remap. Other platforms keep original direct nl_langinfo binding."""
import pathlib,sys,shutil
root=pathlib.Path(sys.argv[1]);here=pathlib.Path(__file__).resolve().parent
w=root/"src/wrapped";src=w/"wrappedlibc.c";hdr=w/"wrappedlibc_private.h"
s=hdr.read_text();line="GO(nl_langinfo, pFi)\n";assert s.count(line)==1
hdr.write_text(s.replace(line,"#ifdef ANDROID\nGOM(nl_langinfo, pFEi)\n#else\n"+line+"#endif\n"))
s=src.read_text();anchor='#include "pf399_glibc_compat_impl.c"\n'
assert s.count(anchor)==1 and "my_nl_langinfo(" not in s and "my_setlocale(" in s
s=s.replace(anchor,anchor+'#include "pf408_locale.h"\n#include "pf408_mprotect_diag.h"\nEXPORT char* my_nl_langinfo(x64emu_t* emu, int item) { (void)emu; return pf408_guest_nl_langinfo(item); }\n')
old="void ctSetup()\n{\n}\n";assert s.count(old)==1
s=s.replace(old,"void ctSetup()\n{\n    pf408_capture_prefix();\n}\n")
old="if(box64_pagesize == X86_PAGE_SIZE) {\n        int ret = mprotect(addr, len, prot);\n"
assert s.count(old)==1
new=old+"#ifdef ANDROID\n        int saved_errno = errno;\n        if(ret) pf408_failed_mprotect(addr, len, prot, saved_errno);\n        errno = saved_errno;\n#endif\n"
s=s.replace(old,new);src.write_text(s)
for name in ("pf408_locale.h","pf408_mprotect_diag.h"):shutil.copyfile(here/name,w/name)
print("PF408_EXACT_ANDROID_CODESET_BINDING_AND_FAILED_MPROTECT_OBSERVATION_ONLY")
