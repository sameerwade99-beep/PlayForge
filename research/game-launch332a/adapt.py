"""Change only the selected Godot software renderer worker count; report CPU flags."""
from pathlib import Path
import sys
p=Path(sys.argv[1]); threads=int(sys.argv[2])
assert threads in (2,4,8)
s=p.read_text()
assert s.count("LP_NUM_THREADS=2")==1
assert s.count("llvmpipe,threads=2,resolution=640x360,audio=Dummy")==1
s=s.replace("LP_NUM_THREADS=2",f"LP_NUM_THREADS={threads}")
s=s.replace("llvmpipe,threads=2,resolution=640x360,audio=Dummy",f"llvmpipe,threads={threads},resolution=640x360,audio=Dummy")
old="    PF325_WINE_LIMIT=2400"
assert s.count(old)==1
s=s.replace(old,'''    awk '/^model name[[:space:]]*:/ && !model {sub(/^[^:]*:[[:space:]]*/, "");print "PF327_GUEST_CPU_MODEL=" $0;model=1}
      /^flags[[:space:]]*:/ && !flags {avx=0;avx2=0;for(i=1;i<=NF;i++){if($i=="avx")avx=1;if($i=="avx2")avx2=1} print "PF327_GUEST_CPU_FLAGS=avx:" avx ",avx2:" avx2;flags=1}' /proc/cpuinfo
'''+old)
p.write_text(s)
