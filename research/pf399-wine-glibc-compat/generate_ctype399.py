#!/usr/bin/env python3
"""Build exactly the glibc C-locale ASCII table representation for the x86 guest.
The host proof compares every value from -128 through 255 with real glibc."""
import pathlib,sys
def b(x):
    if not 0<=x<=127:return 0
    upper=65<=x<=90;lower=97<=x<=122;alpha=upper or lower;digit=48<=x<=57
    xdigit=digit or 65<=x<=70 or 97<=x<=102
    space=x in (9,10,11,12,13,32);blank=x in (9,32)
    printable=32<=x<=126;graph=33<=x<=126;control=x<=31 or x==127
    alnum=alpha or digit;punct=graph and not alnum
    bits=(upper,lower,alpha,digit,xdigit,space,printable,graph,blank,control,punct,alnum)
    return sum((1<<(i+8) if i<8 else 1<<(i-8)) for i,v in enumerate(bits) if v)
def lower(x):
    if x==-1:return -1
    if x<0:return x+256
    return x+32 if 65<=x<=90 else x
def rows(v,fmt):
    return ",\n".join("    "+", ".join(fmt(x) for x in v[i:i+8]) for i in range(0,len(v),8))
out=pathlib.Path(sys.argv[1])
out.write_text("/* Generated exact x86 little-endian glibc C-locale table; see host comparison. */\n"
  +"static const uint16_t pf399_b_data[384] = {\n"+rows([b(x) for x in range(-128,256)],lambda x:f"0x{x:04x}")+"\n};\n"
  +"static const int32_t pf399_lower_data[384] = {\n"+rows([lower(x) for x in range(-128,256)],str)+"\n};\n")
