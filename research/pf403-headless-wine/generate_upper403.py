#!/usr/bin/env python3
"""Generate exactly x86 glibc C-locale toupper table; real host proof compares every index."""
import pathlib,sys
def upper(x):
    if x==-1:return -1
    if x<0:return x+256
    return x-32 if 97<=x<=122 else x
a=[upper(x) for x in range(-128,256)]
rows=",\n".join("    "+", ".join(str(v) for v in a[i:i+8]) for i in range(0,len(a),8))
pathlib.Path(sys.argv[1]).write_text("static const int32_t pf403_upper_data[384] = {\n"+rows+"\n};\n")
