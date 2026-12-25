#!/usr/bin/env python3
"""Only add four C-locale compatibility wrappers to the separate Android candidate."""
import pathlib,sys,subprocess,shutil
root=pathlib.Path(sys.argv[1]); here=pathlib.Path(__file__).resolve().parent
source=root/"src/wrapped/wrappedlibc.c";header=root/"src/wrapped/wrappedlibc_private.h"
def blob(p):return subprocess.check_output(["git","hash-object",str(p)],text=True).strip()
assert blob(source)=="72a8c5d12b448d1e4e53cc555943be036f5a5183"
assert blob(header)=="9d53f3a06cb5d398baf8acf4eb9e7cc61e0fa7e5"
s=header.read_text()
for name,old,new in [("__assert_fail","vFppup","vFEppup"),("__errno_location","pFv","pFEv"),("__ctype_b_loc","pFv","pFEv"),("__ctype_tolower_loc","pFv","pFEv")]:
    line=f"GO({name}, {old})\n"
    assert s.count(line)==1,name
    s=s.replace(line,f"#ifdef ANDROID\nGOM({name}, {new})\n#else\n"+line+"#endif\n")
header.write_text(s)
s=source.read_text()
anchor="#ifdef ANDROID\nvoid ctSetup()\n{\n}\n"
assert s.count(anchor)==1
added="""#ifdef ANDROID
#include "pf399_glibc_compat_impl.c"
EXPORT void my___assert_fail(x64emu_t* emu, const char* a, const char* f, unsigned int l, const char* fn) { (void)emu; pf399_assert_fail(a,f,l,fn); }
EXPORT int* my___errno_location(x64emu_t* emu) { (void)emu; return pf399_errno_location(); }
EXPORT const uint16_t** my___ctype_b_loc(x64emu_t* emu) { (void)emu; return pf399_ctype_b_loc(); }
EXPORT const int32_t** my___ctype_tolower_loc(x64emu_t* emu) { (void)emu; return pf399_ctype_tolower_loc(); }
"""
source.write_text(s.replace(anchor,added+"void ctSetup()\n{\n}\n"))
# Feature macro is already supplied by the upstream compile command. Keep
# the implementation bytes unchanged except the guarded standalone define.
impl=(here/"glibc_compat399.c").read_text()
assert impl.count("#define _GNU_SOURCE\n")==1
(source.parent/"pf399_glibc_compat_impl.c").write_text(impl.replace("#define _GNU_SOURCE\n","#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n"))
subprocess.check_call([sys.executable,str(here/"generate_ctype399.py"),str(source.parent/"ctype399_tables.h")])
print("PF399_EXACT_UPSTREAM_4_ANDROID_WRAPPER_BINDINGS")
