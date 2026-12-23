"""Stage a strictly diagnostic PF345 candidate without touching existing build inputs."""
from pathlib import Path
import argparse
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

SUMMARY = r'''  # Diagnostic only: do not use these counters to relax either SHA gate.
  pixel345() {
    local_file="$1"
    pixel_hash=$(sha256sum "$local_file") || return 1
    pixel_hash=${pixel_hash%% *}
    # Materialize od output first so its exit status cannot be hidden by a pipeline.
    LC_ALL=C od -An -v -tu1 -w4 "$local_file" > pixel345.words || return 1
    LC_ALL=C awk -v file="$local_file" -v hash="$pixel_hash" '
      NF != 4 { bad=1; next }
      {
        if (NR > 4096) {bad=1; next}
        for(i=1;i<=4;i++) if ($i !~ /^[0-9]+$/ || $i>255) bad=1
        x=(NR-1)%64; y=int((NR-1)/64)
        dx=x+0.5-32; if(dx<0) dx=-dx
        green=(file=="rgba.bin" && y+0.5>=6.4 && y+0.5<57.6 && dx<(y+0.5-6.4)/2)
        eg=green?255:0; eb=green?0:255
        if ($1!=0 || $2!=eg || $3!=eb || $4!=255) mismatch++
        if ($1!=eb || $2!=eg || $3!=0 || $4!=255) bgra_mismatch++
        fy=63-y
        fg=(file=="rgba.bin" && fy+0.5>=6.4 && fy+0.5<57.6 && dx<(fy+0.5-6.4)/2)
        if ($1!=0 || $2!=(fg?255:0) || $3!=(fg?0:255) || $4!=255) flip_mismatch++
        if ($1==0 && $2==0 && $3==0 && $4==0) zero++
        if ($1==0 && $2==0 && $3==255 && $4==255) blue++
        if ($1==0 && $2==255 && $3==0 && $4==255) greens++
        if ($4!=255) alpha++
        if(NR==1) first=sprintf("%02x%02x%02x%02x",$1,$2,$3,$4)
        if(NR==2081) center=sprintf("%02x%02x%02x%02x",$1,$2,$3,$4)
        if(NR==4096) last=sprintf("%02x%02x%02x%02x",$1,$2,$3,$4)
      }
      END {
        if(bad || NR!=4096) exit 1
        printf "PF345_PIXELS file=%s sha256=%s mismatch=%d bgra_mismatch=%d flip_mismatch=%d zero=%d blue=%d green=%d alpha_not_255=%d first=%s center=%s last=%s\n",file,hash,mismatch,bgra_mismatch,flip_mismatch,zero,blue,greens,alpha,first,center,last
      }' pixel345.words
  }
  for f in clear.bin rgba.bin; do
    pixel345 "$f" || echo "PF345_PIXEL_SUMMARY_UNAVAILABLE file=$f"
  done
  rm -f pixel345.words
'''

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("unexpected PF344 source anchor")
    return source.replace(old, new, 1)

def draw_candidate(source):
    return replace_once(source, "  clear_ok=0\n", SUMMARY + "\n  clear_ok=0\n")

def integration_candidate(source):
    # Preserve existing PF344 output, explicitly prioritize the two new compact lines.
    old = 'include(24) { it.startsWith("PF344_") }'
    new = 'include(4) { it.startsWith("PF345_PIXEL") }\\n                ' + old
    return replace_once(source, old, new)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    dest = args.destination
    dest.mkdir(parents=True, exist_ok=False)
    draw = draw_candidate((ROOT / "research/pf342-guest/draw.sh").read_text())
    subprocess.run(["/bin/sh", "-n"], input=draw, text=True, check=True)
    (dest / "draw.sh").write_text(draw)
    integration = integration_candidate((ROOT / "research/pf344-android/integrate.py").read_text())
    compile(integration, "integrate.py", "exec")
    (dest / "integrate.py").write_text(integration)
    print("PF345 diagnostic source staged only; guest archive, new pins and APK not built")

if __name__ == "__main__":
    main()
