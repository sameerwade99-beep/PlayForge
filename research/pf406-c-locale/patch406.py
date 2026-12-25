#!/usr/bin/env python3
"""Apply only the reviewed deterministic C/POSIX startup and guest empty-name
mapping to the exact PF403 candidate. All ctype tables and original refusal
conditions remain; unexpected MB_CUR_MAX is additionally rejected."""
import pathlib,sys,subprocess,shutil
root=pathlib.Path(sys.argv[1]);here=pathlib.Path(__file__).resolve().parent
main=root/"src/main.c";w=root/"src/wrapped";src=w/"wrappedlibc.c";hdr=w/"wrappedlibc_private.h"
assert subprocess.check_output(["git","hash-object",str(main)],text=True).strip()=="a91825c4b73d9ce26afc1653abf13ac21c495348"
s=main.read_text()
assert s.count('#include "core.h"\n')==1 and s.count('int main(int argc, const char **argv, char **env) {\n')==1
s=s.replace('#include "core.h"\n','#include "core.h"\n#ifdef ANDROID\n#include "wrapped/pf406_locale.h"\n#endif\n').replace('int main(int argc, const char **argv, char **env) {\n','int main(int argc, const char **argv, char **env) {\n#ifdef ANDROID\n    if (pf406_startup_c() < 0) return 126;\n#endif\n')
main.write_text(s)
s=hdr.read_text();line="GO(setlocale, pFip)\n";assert s.count(line)==1
hdr.write_text(s.replace(line,"#ifdef ANDROID\nGOM(setlocale, pFEip)\n#else\n"+line+"#endif\n"))
s=src.read_text();anchor='#include "pf399_glibc_compat_impl.c"\n';assert s.count(anchor)==1 and "my_setlocale(" not in s
src.write_text(s.replace(anchor,anchor+'EXPORT char* my_setlocale(x64emu_t* emu, int category, const char* name) { (void)emu; return pf406_guest_setlocale(category,name); }\n'))
impl=w/"pf399_glibc_compat_impl.c";s=impl.read_text()
assert s.count('#include "ctype399_tables.h"\n')==1
s=s.replace('#include "ctype399_tables.h"\n','#include "ctype399_tables.h"\n#include "pf406_locale.h"\n')
old='&& uselocale((locale_t)0)==LC_GLOBAL_LOCALE;'
assert s.count(old)==1
s=s.replace(old,'&& uselocale((locale_t)0)==LC_GLOBAL_LOCALE && MB_CUR_MAX==1;')
old='        fputs("PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED\\n",stderr);'
assert s.count(old)==1
s=s.replace(old,'        pf406_locale_report("ctype_b_or_lower_rejected");\n'+old)
impl.write_text(s)
up=w/"pf403_ctype_upper_impl.c";s=up.read_text()
old='        fputs("PF403_CTYPE_UPPER_UNSUPPORTED_LOCALE_FAIL_CLOSED\\n",stderr);'
assert s.count(old)==1
up.write_text(s.replace(old,'        pf406_locale_report("ctype_upper_rejected");\n'+old))
shutil.copyfile(here/"pf406_locale.h",w/"pf406_locale.h")
print("PF406_EXACT_NATIVE_MAIN_AND_C_ENV_EMPTY_NAME_MAPPING_WITH_ALL_PRIOR_CTYPE_GUARDS")
