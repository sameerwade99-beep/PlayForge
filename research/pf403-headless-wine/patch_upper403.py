#!/usr/bin/env python3
"""Add ONLY the proven real C-locale upper table to the previous PF399 Android
candidate; exact PF399 patch has already authenticated upstream source."""
import pathlib,sys,subprocess,shutil
root=pathlib.Path(sys.argv[1]);here=pathlib.Path(__file__).resolve().parent
src=root/"src/wrapped/wrappedlibc.c";hdr=root/"src/wrapped/wrappedlibc_private.h";p=src.parent
s=hdr.read_text()
line="GO(__ctype_toupper_loc, pFv)\n";assert s.count(line)==1
s=s.replace(line,"#ifdef ANDROID\nGOM(__ctype_toupper_loc, pFEv)\n#else\n"+line+"#endif\n")
hdr.write_text(s)
s=src.read_text();anchor='#include "pf399_glibc_compat_impl.c"\n'
assert s.count(anchor)==1 and "EXPORT const int32_t** my___ctype_tolower_loc" in s
s=s.replace(anchor,anchor+'#include "pf403_ctype_upper_impl.c"\nEXPORT const int32_t** my___ctype_toupper_loc(x64emu_t* emu) { (void)emu; return pf403_ctype_toupper_loc(); }\n')
src.write_text(s)
shutil.copyfile(here/"ctype_upper403.c",p/"pf403_ctype_upper_impl.c")
shutil.copyfile(here.parent/"pf399-wine-glibc-compat"/"glibc_compat399.h",p/"glibc_compat399.h")
subprocess.check_call([sys.executable,str(here/"generate_upper403.py"),str(p/"ctype403_upper_table.h")])
print("PF403_EXACT_ADDITIONAL_ANDROID_C_UPPER_BINDING_ONLY")
