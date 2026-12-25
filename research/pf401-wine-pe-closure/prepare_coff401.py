#!/usr/bin/env python3
"""Recreate exact arithmetic body using public Win32 ABI declarations for
LLVM COFF compilation when the hosted runner lacks Mingw/Windows headers."""
import pathlib,subprocess,sys
p,q=map(pathlib.Path,sys.argv[1:])
assert subprocess.check_output(["git","hash-object",str(p)],text=True).strip()=="098404bbbaa11daccaccc3d1a20a2457a3650bc7"
s=p.read_text();assert s.count("#include <windows.h>")==1
decl="""typedef unsigned long DWORD;
typedef int BOOL;
typedef void *HANDLE;
#define NULL ((void*)0)
#define STD_OUTPUT_HANDLE ((DWORD)-11)
__declspec(dllimport) HANDLE GetStdHandle(DWORD);
__declspec(dllimport) BOOL WriteFile(HANDLE,const void*,DWORD,DWORD*,void*);
__declspec(dllimport) __declspec(noreturn) void ExitProcess(unsigned int);
_Static_assert(sizeof(DWORD)==4 && sizeof(HANDLE)==8 && sizeof(BOOL)==4,"Windows x64 ABI");
"""
q.write_text(s.replace("#include <windows.h>",decl))
print("PF401_EXACT_ARITHMETIC_BODY_PUBLIC_WIN32_ABI_DECLARATIONS_ONLY")
