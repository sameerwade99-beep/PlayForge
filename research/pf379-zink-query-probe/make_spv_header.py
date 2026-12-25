"""Convert reviewed Vulkan 1.1 SPIR-V byte streams to aligned uint32_t C arrays.
Run external spirv-val --target-env vulkan1.1 first. This script does not
compile or validate instructions, and never fetches a shader."""
import argparse,hashlib,pathlib,struct

def read_spv(path):
    data=path.read_bytes()
    if len(data)<20 or len(data)%4 or len(data)>65536:
        raise ValueError(f"SPIR-V length not bounded/aligned: {path.name}")
    words=struct.unpack("<"+"I"*(len(data)//4),data)
    if words[0]!=0x07230203 or words[1] not in (0x00010000,0x00010100,0x00010200,0x00010300) or not words[3] or words[4]!=0:
        raise ValueError(f"SPIR-V header unsupported for Vulkan1.1: {path.name}")
    return data,words

def array(name,words):
    rows=[]
    for i in range(0,len(words),8):
        rows.append("    "+", ".join(f"0x{w:08x}u" for w in words[i:i+8])+",")
    return f"static const uint32_t {name}[] = {{\n"+"\n".join(rows)+"\n};\n"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("vert",type=pathlib.Path);ap.add_argument("frag",type=pathlib.Path)
    ap.add_argument("output",type=pathlib.Path)
    a=ap.parse_args();vert,vw=read_spv(a.vert);frag,fw=read_spv(a.frag)
    vd=hashlib.sha256(vert).hexdigest();fd=hashlib.sha256(frag).hexdigest()
    head=("#ifndef PF379_VK_OCCLUSION_SPV_H\n#define PF379_VK_OCCLUSION_SPV_H\n"
          "#include <stdint.h>\n"
          f"/* vertex SPIR-V SHA256 {vd}; fragment SPIR-V SHA256 {fd}. */\n")
    a.output.write_text(head+array("pf379_vert_spv",vw)+array("pf379_frag_spv",fw)+"#endif\n")
    print(f"PF379_VERTEX_SPV_SHA256 {vd} bytes={len(vert)}")
    print(f"PF379_FRAGMENT_SPV_SHA256 {fd} bytes={len(frag)}")
    print(f"PF379_SPV_HEADER_SHA256 {hashlib.sha256(a.output.read_bytes()).hexdigest()}")

if __name__=="__main__":
    main()
