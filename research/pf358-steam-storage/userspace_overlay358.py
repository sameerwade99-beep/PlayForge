"""Synthetic hosted userspace FUSE overlay compatibility only. Never used in production payload."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
def sha(data):return hashlib.sha256(data).hexdigest()
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
def main():
    source,prefix,tools,out=map(pathlib.Path,sys.argv[1:])
    base=source.read_bytes();boot=prefix.read_bytes()
    assert len(base)==36994324 and sha(base)=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
    assert sha(boot)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
    assert base.startswith(boot)
    entries=parse(gzip.decompress(base[len(boot):]))
    assert sum(n=="init-guest" for n,h,b in entries)==sum(n=="init" for n,h,b in entries)==1
    old=next(b for n,h,b in entries if n=="init-guest").decode()
    probe=r'''
  # PF357 synthetic test only. Private scratch, no source writes.
  test "$entry" = DirectRead355.exe
  test -f /mnt/game355/data/loss.rpf
  pf357_state=unsupported
  pf357_base=/home/pfprobe/pf309/pf357-overlay-test
  test ! -e "$pf357_base"
  test "$(df -P /home/pfprobe/pf309 | awk 'NR==2 {print $1}')" = /dev/sdc
  mkdir -m 0711 "$pf357_base"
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
      LD_LIBRARY_PATH=/pf358-overlay-tools /pf358-overlay-tools/fuse-overlayfs --version
      PATH=/pf358-overlay-tools:$PATH LD_LIBRARY_PATH=/pf358-overlay-tools /pf358-overlay-tools/fuse-overlayfs -f -o "lowerdir=/mnt/game355,upperdir=$pf357_base/loop/upper,workdir=$pf357_base/loop/work,nosuid,nodev,noexec,allow_other,default_permissions" "$pf357_base/merged" > "$pf357_base/overlay.log" 2>&1 &
      pf358_overlay_pid=$!
      pf358_tries=0
      while ! grep -q " $pf357_base/merged fuse" /proc/mounts; do
        if ! kill -0 "$pf358_overlay_pid"; then break; fi
        pf358_tries=$((pf358_tries+1)); if test "$pf358_tries" -ge 20; then break; fi
        sleep 1
      done
      if grep -q " $pf357_base/merged fuse" /proc/mounts; then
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
        test "$(id -u pfprobe)" = 1000
        su -s /bin/sh -c "chmod u+w '$pf357_merge' '$pf357_merge/large.rpf' && printf X >> '$pf357_merge/large.rpf'" pfprobe
        echo PF358_OVERLAY_UNPRIVILEGED_COPY_UP_OK
        test "$(stat -c %s "$pf357_upper/large.rpf")" = 2097930
        test "$(stat -c %s "$pf357_lower/large.rpf")" = 2097929
        test "$(sha256sum "$pf357_lower/large.rpf" | awk '{print $1}')" = "$pf357_hash"
        echo PF357_OVERLAY_COPY_UP_ORIGINAL_UNCHANGED
        su -s /bin/sh -c "mv '$pf357_merge/empty.rpf' '$pf357_merge/renamed.rpf'" pfprobe
        test -f "$pf357_lower/empty.rpf"
        test ! -e "$pf357_lower/renamed.rpf"
        test ! -e "$pf357_merge/empty.rpf"
        test -f "$pf357_merge/renamed.rpf"
        su -s /bin/sh -c "rm -f '$pf357_merge/renamed.rpf'" pfprobe </dev/null
        test ! -e "$pf357_merge/renamed.rpf"
        test -f "$pf357_lower/empty.rpf"
        echo PF357_OVERLAY_RENAME_WHITEOUT_SOURCE_UNCHANGED
        # A sparse logical length may exceed the physical backing. Require an
        # actual nonzero write result and ENOSPC, plus physical cap and cleanup.
        test ! -e "$pf357_lower/cap.bin"
        test ! -e "$pf357_merge/cap.bin"
        if su -s /bin/sh -c "dd if=/dev/zero of='$pf357_merge/cap.bin' bs=1048576 count=16 conv=fsync" pfprobe </dev/null > "$pf357_base/cap.stdout" 2> "$pf357_base/cap.stderr"; then
          echo PF357_OVERLAY_CAP_UNEXPECTEDLY_ACCEPTED
          exit 74
        else
          pf358_cap_rc=$?
        fi
        test "$pf358_cap_rc" -ne 0
        cat "$pf357_base/cap.stderr"
        grep -F 'No space left on device' "$pf357_base/cap.stderr"
        test ! -e "$pf357_lower/cap.bin"
        test "$(stat -c %s "$pf357_base/cap.raw")" = 8388608
        pf358_fs_bytes=$(df -P -B1 "$pf357_base/loop" | awk 'NR==2 {print $2}')
        test "$pf358_fs_bytes" -gt 0 && test "$pf358_fs_bytes" -le 8388608
        pf358_logical=0; pf358_allocated=0
        if test -e "$pf357_upper/cap.bin"; then
          test -f "$pf357_upper/cap.bin"
          pf358_logical=$(stat -c %s "$pf357_upper/cap.bin")
          pf358_blocks=$(stat -c %b "$pf357_upper/cap.bin")
          pf358_allocated=$((pf358_blocks*512))
        fi
        test "$pf358_allocated" -ge 0 && test "$pf358_allocated" -le 8388608
        echo "PF358_OVERLAY_CAP_PHYSICAL rc=$pf358_cap_rc logical=$pf358_logical allocated=$pf358_allocated fs_bytes=$pf358_fs_bytes backing=8388608"
        su -s /bin/sh -c "rm -f '$pf357_merge/cap.bin'" pfprobe </dev/null
        test ! -e "$pf357_merge/cap.bin" && test ! -e "$pf357_upper/cap.bin" && test ! -e "$pf357_lower/cap.bin"
        test "$(stat -c %s "$pf357_base/cap.raw")" = 8388608
        echo PF358_OVERLAY_CAP_CLEANUP_NO_PERSISTED_OUTPUT
        echo PF357_OVERLAY_CAP_8M_FAIL_CLOSED
        test ! -e "$pf357_upper/loss.rpf"
        echo PF357_OVERLAY_TEST_READY_FOR_SOURCE_LOSS
      else
        echo PF358_OVERLAY_BLOCKED_USERSPACE_MOUNT
        cat "$pf357_base/overlay.log"
        kill "$pf358_overlay_pid" 2>/dev/null || :
        wait "$pf358_overlay_pid" || :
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
    pf358_loss_wait=0
    while kill -0 "$pf355_pid" 2>/dev/null && test "$pf358_loss_wait" -lt 5; do
      pf358_loss_wait=$((pf358_loss_wait+1)); sleep 1
    done
    if kill -0 "$pf355_pid" 2>/dev/null; then kill -KILL "$pf355_pid"; fi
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
    wait "$pf358_overlay_pid" || :
    cat "$pf357_base/overlay.log"
    umount "$pf357_base/loop"
    echo PF357_OVERLAY_RESEARCH_COMPLETE
  fi
  test "$pf357_base" = /home/pfprobe/pf309/pf357-overlay-test
  rm -rf "$pf357_base"
  if grep -q ' /mnt/game355 fuse' /proc/mounts; then umount /mnt/game355; fi
  wait "$pf355_pid" || :
'''
    modified=once(modified,'  umount /mnt/game355\n  wait "$pf355_pid" || :\n',cleanup)
    subprocess.run(["sh","-n"],input=modified,text=True,check=True)
    original_init=next(b for n,h,b in entries if n=="init").decode()
    tool_names=("fuse-overlayfs","fusermount3","libfuse3.so.3")
    transfer=r'''
test ! -e /newroot/pf358-overlay-tools
/bin/busybox mkdir -m 0755 /newroot/pf358-overlay-tools
for tool in fuse-overlayfs fusermount3 libfuse3.so.3; do
  test -f /pf358-"$tool"
  /bin/busybox cp /pf358-"$tool" /newroot/pf358-overlay-tools/"$tool"
  /bin/busybox cmp /pf358-"$tool" /newroot/pf358-overlay-tools/"$tool"
done
/bin/busybox chmod 0755 /newroot/pf358-overlay-tools/fuse-overlayfs /newroot/pf358-overlay-tools/fusermount3
/bin/busybox chmod 0644 /newroot/pf358-overlay-tools/libfuse3.so.3
echo PF358_OFFICIAL_OVERLAY_RESEARCH_TOOLS_STAGED
'''
    new_init=once(original_init,'echo PF355_CONTROL_METADATA_ONLY\n',transfer+'echo PF355_CONTROL_METADATA_ONLY\n')
    subprocess.run(["sh","-n"],input=new_init,text=True,check=True)
    additions={"pf358-"+n:(tools/n).read_bytes() for n in tool_names}
    assert all(1<=len(v)<=1024*1024 for v in additions.values())
    assert not any(n in additions for n,h,b in entries)
    template=next(h for n,h,b in entries if n=="pf355-fuse")
    ino=max(h[0] for n,h,b in entries)
    new_entries=[]
    for n,b in additions.items():
        ino+=1
        h=template.copy();h[0]=ino
        h[1]=(h[1]&0o170000)|(0o644 if n.endswith(".so.3") else 0o755)
        new_entries.append((n,h,b))
    replacements={"init":new_init.encode(),"init-guest":modified.encode()}
    changed=[(n,h,replacements.get(n,b)) for n,h,b in entries[:-1]]+new_entries+[entries[-1]]
    suffix=gzip.compress(pack(changed),compresslevel=6,mtime=0)
    decoded=parse(gzip.decompress(suffix))
    excluded=set(replacements)|set(additions)
    assert [(n,h,b) for n,h,b in decoded if n not in excluded]==[(n,h,b) for n,h,b in entries if n not in excluded]
    assert {n:b for n,h,b in decoded if n in excluded}==dict(replacements,**additions)
    out.write_bytes(boot+suffix)
    print("PF358_SYNTHETIC_USERSPACE_OVERLAY_ONLY_DELTA",sha(base),sha(out.read_bytes()),{n:sha(b) for n,b in additions.items()})
if __name__=="__main__":main()
