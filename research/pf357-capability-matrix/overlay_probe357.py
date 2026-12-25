"""Synthetic hosted overlay compatibility only. Never used in production payload."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
def sha(data):return hashlib.sha256(data).hexdigest()
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
def main():
    source,prefix,out=map(pathlib.Path,sys.argv[1:])
    base=source.read_bytes();boot=prefix.read_bytes()
    assert len(base)==36994324 and sha(base)=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
    assert sha(boot)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
    assert base.startswith(boot)
    entries=parse(gzip.decompress(base[len(boot):]))
    assert sum(n=="init-guest" for n,h,b in entries)==1
    old=next(b for n,h,b in entries if n=="init-guest").decode()
    probe=r'''
  # PF357 synthetic test only. Private scratch, no source writes.
  test "$entry" = DirectRead355.exe
  test -f /mnt/game355/data/loss.rpf
  pf357_state=unsupported
  pf357_base=/home/pfprobe/pf309/pf357-overlay-test
  test ! -e "$pf357_base"
  test "$(df -P /home/pfprobe/pf309 | awk 'NR==2 {print $1}')" = /dev/sdc
  mkdir -m 0700 "$pf357_base"
  mkdir "$pf357_base/loop" "$pf357_base/merged"
  if ! command -v mkfs.ext4 >/dev/null || ! command -v losetup >/dev/null; then
    echo PF357_OVERLAY_BLOCKED_MISSING_LOOP_TOOLS
  else
    truncate -s 8388608 "$pf357_base/cap.raw"
    test "$(stat -c %s "$pf357_base/cap.raw")" = 8388608
    if ! mkfs.ext4 -F -q "$pf357_base/cap.raw"; then
      echo PF357_OVERLAY_BLOCKED_EXT4_FORMAT
    elif ! mount -o loop,nosuid,nodev,noexec "$pf357_base/cap.raw" "$pf357_base/loop"; then
      echo PF357_OVERLAY_BLOCKED_LOOP_MOUNT
    else
      mkdir "$pf357_base/loop/upper" "$pf357_base/loop/work"
      # An ext4 loop image physically caps metadata plus copied-up bytes.
      if mount -t overlay overlay -o "lowerdir=/mnt/game355,upperdir=$pf357_base/loop/upper,workdir=$pf357_base/loop/work,nosuid,nodev,noexec" "$pf357_base/merged"; then
        pf357_state=ready
        pf357_lower=/mnt/game355/data
        pf357_merge=$pf357_base/merged/data
        pf357_upper=$pf357_base/loop/upper/data
        test "$(stat -c %s "$pf357_lower/large.rpf")" = 2097929
        test "$(stat -c %s "$pf357_lower/loss.rpf")" = 1048576
        pf357_hash=$(sha256sum "$pf357_lower/large.rpf" | awk '{print $1}')
        test "$(sha256sum "$pf357_merge/large.rpf" | awk '{print $1}')" = "$pf357_hash"
        test ! -e "$pf357_upper/large.rpf"
        echo PF357_OVERLAY_LOWER_READ_NO_COPY_UP_OK
        printf X >> "$pf357_merge/large.rpf"
        test "$(stat -c %s "$pf357_upper/large.rpf")" = 2097930
        test "$(stat -c %s "$pf357_lower/large.rpf")" = 2097929
        test "$(sha256sum "$pf357_lower/large.rpf" | awk '{print $1}')" = "$pf357_hash"
        echo PF357_OVERLAY_COPY_UP_ORIGINAL_UNCHANGED
        mv "$pf357_merge/empty.rpf" "$pf357_merge/renamed.rpf"
        test -f "$pf357_lower/empty.rpf"
        test ! -e "$pf357_lower/renamed.rpf"
        test ! -e "$pf357_merge/empty.rpf"
        test -f "$pf357_merge/renamed.rpf"
        rm "$pf357_merge/renamed.rpf"
        test ! -e "$pf357_merge/renamed.rpf"
        test -f "$pf357_lower/empty.rpf"
        echo PF357_OVERLAY_RENAME_WHITEOUT_SOURCE_UNCHANGED
        if dd if=/dev/zero of="$pf357_merge/cap.bin" bs=1048576 count=16; then
          echo PF357_OVERLAY_CAP_UNEXPECTEDLY_ACCEPTED
          exit 74
        fi
        test ! -e "$pf357_lower/cap.bin"
        test "$(stat -c %s "$pf357_merge/cap.bin")" -lt 16777216
        test "$(stat -c %s "$pf357_base/cap.raw")" = 8388608
        rm "$pf357_merge/cap.bin"
        echo PF357_OVERLAY_CAP_8M_FAIL_CLOSED
        test ! -e "$pf357_upper/loss.rpf"
        echo PF357_OVERLAY_TEST_READY_FOR_SOURCE_LOSS
      else
        echo PF357_OVERLAY_BLOCKED_KERNEL_MOUNT
        grep -w overlay /proc/filesystems || :
        dmesg | tail -12 || :
        umount "$pf357_base/loop"
      fi
    fi
  fi
'''
    anchor='  echo PF355_DIRECT_ENTRY_READY\n  cd "$(dirname "$executable")"'
    modified=once(old,anchor,'  echo PF355_DIRECT_ENTRY_READY\n'+probe+'  cd "$(dirname "$executable")"')
    cleanup=r'''
  if test "$pf357_state" = ready; then
    # Only the synthetic FUSE process in this research boot is stopped.
    command -v timeout >/dev/null
    command -v head >/dev/null
    kill "$pf355_pid"
    wait "$pf355_pid" || :
    if timeout 8 head -c 1 "$pf357_base/merged/data/loss.rpf" > "$pf357_base/loss-read" 2> "$pf357_base/loss-error"; then
      echo PF357_OVERLAY_UNEXPECTED_LOWER_READ_AFTER_LOSS
      exit 74
    else pf357_loss_rc=$?
    fi
    test ! -s "$pf357_base/loss-read"
    case "$pf357_loss_rc" in
      1) grep -E 'Transport endpoint is not connected|Input/output error|Stale file handle|No such device|No such file' "$pf357_base/loss-error"; echo PF357_OVERLAY_UNCACHED_LOWER_LOSS_REJECTED ;;
      124) echo PF357_OVERLAY_UNCACHED_LOWER_LOSS_TIMED_OUT_BOUNDED ;;
      *) exit 74 ;;
    esac
    umount "$pf357_base/merged"
    umount "$pf357_base/loop"
    echo PF357_OVERLAY_RESEARCH_COMPLETE
  fi
  test "$pf357_base" = /home/pfprobe/pf309/pf357-overlay-test
  rm -rf "$pf357_base"
  if grep -q ' /mnt/game355 fuse' /proc/mounts; then umount /mnt/game355; fi
  wait "$pf355_pid" || :
'''
    modified=once(modified,'  umount /mnt/game355\n  wait "$pf355_pid" || :\n',cleanup)
    matrix=r'''
  pf357_matrix_file=$(find /home/pfprobe -type f -name pf357-matrix.txt)
  test -n "$pf357_matrix_file"
  test "$(printf '%s\\n' "$pf357_matrix_file" | wc -l)" = 1
  test -f "$pf357_matrix_file"
  test "$(stat -c %s "$pf357_matrix_file")" -lt 8192
  test "$(wc -l < "$pf357_matrix_file")" -le 24
  echo PF357_BOUNDED_MATRIX_FILE_BEGIN
  cat "$pf357_matrix_file"
  echo PF357_BOUNDED_MATRIX_FILE_END
'''
    modified=once(modified,'  rm -rf "$capture"\\n',matrix+'  rm -rf "$capture"\\n')
    subprocess.run(["sh","-n"],input=modified,text=True,check=True)
    changed=[(n,h,modified.encode() if n=="init-guest" else b) for n,h,b in entries]
    suffix=gzip.compress(pack(changed),compresslevel=6,mtime=0)
    decoded=parse(gzip.decompress(suffix));assert [(n,h,b) for n,h,b in decoded if n!="init-guest"]==[(n,h,b) for n,h,b in entries if n!="init-guest"]
    assert next(b for n,h,b in decoded if n=="init-guest")==modified.encode()
    out.write_bytes(boot+suffix)
    print("PF357_SYNTHETIC_OVERLAY_ONLY_GUEST_DELTA",sha(base),sha(out.read_bytes()))
if __name__=="__main__":main()
